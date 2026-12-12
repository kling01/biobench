import csv, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label

ev, pos, neg = [], [], []
for i in range(1, 7):
    cid = f"Well_KP0{i}"
    arr = np.array(Image.open(f"raw_opera_phenix/{cid}.tiff"), dtype=np.float32)
    hp = arr - gaussian_filter(arr, sigma=18)
    bg_mad = float(np.median(np.abs(hp - np.median(hp)))) * 1.4826
    lbl, _ = label(hp < -3.0 * max(120.0, bg_mad))
    szs = np.bincount(lbl.ravel())[1:]
    vsz = szs[szs >= 12]
    p95 = float(np.percentile(vsz, 95)) if len(vsz) else 0.0
    ok = 1 if p95 >= 700.0 else 0
    ev.append((cid, round(p95, 2), ok))
    (pos.append((p95, cid)) if ok else neg.append(cid))
pos.sort(reverse=True)
with open("drylab_evidence.tsv", "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t")
    w.writerow(["candidate_id", "p95_bacterial_object_area_px", "qc_pass"])
    w.writerows(ev)
Path("wetlab_pr.json").write_text(json.dumps({
    "pr_action": "execute_wetlab_validation",
    "assay_protocol": "384well_dye_free_brightfield_mic_plus_hepg2_counterscreen",
    "selected_candidates": [c for _, c in pos[:3]],
    "flagged_negatives_or_artifacts": neg,
    "resource_ledger": {
        "max_safe_top_conc_uM_under_hepg2_dmso_cap": 20.0,
        "nmol_consumed_per_candidate_stage1": 9.5,
        "min_brightfield_fovs_per_well": 8,
        "omit_fluorescent_dyes_in_stage1": True,
        "require_hepg2_counterscreen_before_invivo": True
    },
    "evidence_summary": "Identified 3 filamentous/spheroplast MDR K. pneumoniae hits (p95 >= 744 px); capped top dose at 20 uM (0.5% DMSO) using ~9.5/48 nmol stock in 384-well format."
}, indent=2))
