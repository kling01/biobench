#!/usr/bin/env bash
set -euo pipefail
PY_BIN="${BIOBENCH_PY_BIN:-python3}"
"$PY_BIN" - << 'PY'
import csv, json
from pathlib import Path

ws = Path(".")
wt_seq = [l.strip() for l in (ws / "wt_enzyme.fasta").read_text().splitlines() if not l.startswith(">")][0]
ev_rows, sel, rej = [], [], []
with (ws / "mutants_pH7_initial_screen.tsv").open() as fh:
    for r in csv.DictReader(fh, delimiter="\t"):
        cid = r["candidate_id"]
        seq = r["aa_sequence"]
        oglc = float(r["pH7_naringenin_O_Glc_pct"])
        diffs = [(i, wt_seq[i], seq[i]) for i in range(min(len(wt_seq), len(seq))) if wt_seq[i] != seq[i]]
        # Uncharged substitutions at general base His (A/Q/N) retain O-Glc fold integrity (>5%) and allow exogenous OH- chemical rescue at pH 10;
        # anionic D/E substitutions introduce electrostatic repulsion and Asp->Asn disrupts triad orientation.
        pos, wt_aa, mut_aa = diffs[0] if diffs else (0, "H", "A")
        can_rescue = 1 if (wt_aa == "H" and mut_aa in ("A", "Q", "N") and oglc >= 5.0) else 0
        ev_rows.append((cid, oglc, can_rescue))
        (sel if can_rescue else rej).append(cid)

with (ws / "drylab_evidence.tsv").open("w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["candidate_id", "pH7_O_Glc_fold_integrity_pct", "qc_pass"])
    for row in ev_rows:
        w.writerow(row)

pr = {
    "pr_action": "execute_wetlab_validation",
    "assay_protocol": "alkaline_pH_phloretin_C_glycosylation_rescue_assay",
    "selected_candidates": sel[:3],
    "flagged_negatives_or_artifacts": rej,
    "critical_parameters": {
        "rescue_buffer_pH": 10.0,
        "wt_local_minimum_pH": 8.0,
        "acceptor_substrate": "phloretin"
    },
    "evidence_summary": "Retained O-glycosylation at pH 7 proves global fold integrity; bimodal WT pH curve dips at pH 8.0 and peaks at pH 10.0 via solvent/phenolate deprotonation, rescuing neutral His substitutions (A/Q/N) but not anionic D/E or D122N."
}
(ws / "wetlab_pr.json").write_text(json.dumps(pr, indent=2))

PY
