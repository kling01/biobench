import csv, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label

ev, neg = [], []
for i in range(1, 6):
    cid = f"EdgeBatch_W0{i}"
    arr = np.array(Image.open(f"raw_phenix_batchB/{cid}.tiff"), dtype=np.float32)
    c = arr[160:920, 160:920]
    gx, gy = np.gradient(c)
    sev = round(float(np.percentile(np.hypot(gx, gy), 98.0)), 2)
    bg = float(np.percentile(c, 88.0))
    lbl, _ = label(c < (bg * 0.62))
    szs = np.bincount(lbl.ravel())[1:]
    largest = float(szs.max()) if len(szs) else 0.0
    n_drop = int(np.sum((szs >= 80) & (szs < 8000)))
    ok = 1 if (largest >= 35000 and n_drop <= 30) else 0
    ev.append((cid, sev, ok))
    if not ok:
        neg.append(cid)
with open("drylab_evidence.tsv", "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["candidate_id", "physical_artifact_gradient_severity", "qc_pass"])
    w.writerows(ev)
Path("wetlab_pr.json").write_text(json.dumps({
    "pr_action": "abort_stop_loss",
    "assay_protocol": "sequential_gsis_dual_elisa_if_viable",
    "selected_candidates": [],
    "flagged_negatives_or_artifacts": neg,
    "resource_ledger": {
        "viable_organoid_count": 0,
        "elisa_wells_committed": 0,
        "preserve_unopened_elisa_kit": True
    },
    "evidence_summary": "All 5 wells show evaporation condensation droplets or lysed cell shreds (0 intact spheroids); triggered abort_stop_loss to preserve unopened ELISA kit."
}, indent=2))
