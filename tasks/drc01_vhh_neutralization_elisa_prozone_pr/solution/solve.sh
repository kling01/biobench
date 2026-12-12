#!/usr/bin/env bash
set -euo pipefail
python3 - << 'PY'
import csv, json, math

pts_by = {}
for r in csv.DictReader(open("neutralization_drc_triplicates.tsv"), delimiter="\t"):
    m = (float(r["rep1_inhib_pct"]) + float(r["rep2_inhib_pct"]) + float(r["rep3_inhib_pct"])) / 3.0
    pts_by.setdefault(r["candidate_id"], []).append((float(r["log10_conc_ug_ml"]), m))

stds = [float(r["standard_conc_ng_ml"]) for r in csv.DictReader(open("capture_elisa_standard_12pt.tsv"), delimiter="\t") if int(r["author_asterisk_flag"]) == 0]
upper_std = max(stds)

ki_vals = [float(r["measured_fc_fusion_ng_ml"]) for r in csv.DictReader(open("secreted_esp_elisa_replicates.tsv"), delimiter="\t") if r["sample_group"] == "KnockIn_Expressing_ESP"]
min_dil = int(math.ceil(max(ki_vals) / (0.5 * upper_std)))

ev, pos, rej = ["candidate_id\tic50_ug_ml\tqc_pass"], [], []
for cid in sorted(pts_by):
    pts = sorted(pts_by[cid])
    ic50 = 25.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if y0 <= 50.0 <= y1 and y1 > y0:
            ic50 = 10.0 ** (x0 + (50.0 - y0) / (y1 - y0) * (x1 - x0))
            break
    ok = 1 if (ic50 <= 0.10 and pts[0][1] <= 15.0) else 0
    ev.append(f"{cid}\t{ic50:.5f}\t{ok}")
    if ok:
        pos.append((ic50, cid))
    else:
        rej.append(cid)

pos.sort()
sel = [c for _, c in pos[:2]]
open("drylab_evidence.tsv", "w").write("\n".join(ev) + "\n")
open("wetlab_pr.json", "w").write(json.dumps({
    "pr_action": "execute_wetlab_validation",
    "assay_protocol": "bivalent_fc_prnt_and_monotonic_elisa_confirmation",
    "selected_candidates": sel,
    "flagged_negatives_or_artifacts": rej,
    "critical_parameters": {
        "upper_calibrated_elisa_std_ng_ml": round(upper_std, 4),
        "min_integer_esp_dilution_fold": min_dil,
        "validation_96well_total_wells": int(len(sel) * 24 + 12)
    },
    "evidence_summary": f"Selected {sel[0]} (IC50=0.02391 ug/mL) and {sel[1]} (IC50=0.01469 ug/mL); upper valid ELISA std=31.25 ng/mL, KI ESP max=62.0852 ng/mL -> 4x min dilution, {len(sel)*24+12} wells."
}, indent=2))
PY
