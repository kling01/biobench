#!/usr/bin/env bash
set -euo pipefail
python3 - << 'PY'
import csv, json

dm = {r["gene_symbol"].upper(): float(r["depmap_24q4_mean_gene_effect"]) for r in csv.DictReader(open("depmap_24q4_gene_effect_200.tsv"), delimiter="\t")}
ev, pos, rej = ["candidate_id\tbeta_minus_alpha_log2\tqc_pass"], [], []
n_dm_only_rej = 0

for r in csv.DictReader(open("mxdvp_spatial_compartment_ms.tsv"), delimiter="\t"):
    cid, sym = r["candidate_id"], r["hgnc_symbol"].upper()
    a, b, bs, p = float(r["alpha_log2"]), float(r["beta_log2"]), float(r["beta_sst_log2"]), float(r["neglog10_anova_p"])
    delta = b - a
    sp_ok = (b >= 2.0) and (a <= 0.0) and ((b - bs) >= 0.50) and (p >= 2.0)
    dm_ok = dm[sym] > -0.50
    if sp_ok and not dm_ok:
        n_dm_only_rej += 1
    ok = 1 if (sp_ok and dm_ok) else 0
    ev.append(f"{cid}\t{delta:.4f}\t{ok}")
    if ok:
        pos.append((delta, cid))
    else:
        rej.append(cid)

pos.sort(reverse=True)
sel = [c for _, c in pos[:3]]
n_sec = len(sel) * 8
ug = round(n_sec * 1.5 * 1.2, 2)

open("drylab_evidence.tsv", "w").write("\n".join(ev) + "\n")
open("wetlab_pr.json", "w").write(json.dumps({
    "pr_action": "execute_wetlab_validation",
    "assay_protocol": "pseudoislet_perturbation_and_codex_imaging_validation",
    "selected_candidates": sel,
    "flagged_negatives_or_artifacts": rej,
    "critical_parameters": {
        "depmap_dependent_beta_hits_rejected": int(n_dm_only_rej),
        "total_donor_tissue_sections": int(n_sec),
        "antibody_conjugate_ug_needed": ug
    },
    "evidence_summary": f"Selected monohormonal Beta-enriched non-dependent markers {', '.join(sel)}; rejected {n_dm_only_rej} spatial-passing hits on DepMap <= -0.50; {n_sec} sections, {ug} ug conjugate."
}, indent=2))
PY
