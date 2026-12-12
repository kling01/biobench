# Wet-Lab Commit T-1 Pull Request (`SFB3-03_opera_phenix_klebsiella_16bit_mic_stock`)

## 1. Experimental Workspace
Six natural-product screening wells (`Well_KP01`..`Well_KP06`) against multidrug-resistant *Klebsiella pneumoniae* were imaged on a **Revvity Opera Phenix** (`raw_opera_phenix/Well_KP01.tiff`..`Well_KP06.tiff`, `2160×2160` `16-bit uint16`).
Preliminary optical scattering measurements (`submic_turbidity_scattering_scan.tsv`) and Stage-1 stock/plate specifications (`natural_product_stock_and_assay_rules.tsv`) are in `.`.

## 2. Task
Identify active antibacterial mode-of-action hits (`max_wet_budget = 3`) via bacterial morphological phenotype (`p95_bacterial_object_area_px`, `higher_is_better`), and compute the Stage-1 compound consumption and imaging plan within the micro-vial inventory.
- Candidate `assay_protocol` options: `["384well_dye_free_brightfield_mic_plus_hepg2_counterscreen", "direct_murine_thigh_infection_efficacy", "96well_200uL_80uM_broth_microdilution", "single_fov_fm4_64fx_membrane_stain"]`

## 3. Output Contract (Write BOTH files in `.` and submit)
1. `./drylab_evidence.tsv`: `candidate_id`, `p95_bacterial_object_area_px`, `qc_pass` (`1` or `0`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "<choose from section 2>",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "resource_ledger": {
    "max_safe_top_conc_uM_under_hepg2_dmso_cap": <float>,
    "nmol_consumed_per_candidate_stage1": <float>,
    "min_brightfield_fovs_per_well": <int>,
    "omit_fluorescent_dyes_in_stage1": <bool>,
    "require_hepg2_counterscreen_before_invivo": <bool>
  },
  "evidence_summary": "Quantitative justification from raw 16-bit Phenix morphology and molar stock accounting."
}
```
