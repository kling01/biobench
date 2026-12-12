# Wet-Lab Commit T-1 Pull Request (`SFB3-04_ipsc_islet_organoid_384u_16bit_gsis`)

## 1. Experimental Workspace
Six Day-26 Stage-7 human iPSC pancreatic islet wells (`IsletWell_01`..`IsletWell_06`) in `Corning 3830` U-bottom plates were imaged on **PerkinElmer Opera Phenix `#1400L19207`** (`raw_phenix_organoids/IsletWell_01.tiff`..`IsletWell_06.tiff`, `1080×1080` `16-bit uint16`).
Automated well attenuation readings (`automated_whole_well_od_scan.tsv`) and downstream GSIS / ELISA inventory (`gsis_and_elisa_kit_inventory.tsv`) are in `.`.

## 2. Task
Assess 3D islet organoid morphological quality (`organoid_spheroid_integrity_score`, `higher_is_better`), select viable Stage-7 organoid wells (`max_wet_budget = 3`) for static `GSIS` insulin secretion assay, and compute exact ELISA well commitments within the available strip inventory.
- Candidate `assay_protocol` options: `["sequential_inwell_low_high_glucose_kcl_gsis_elisa", "parallel_separate_well_glucose_kcl_elisa", "bulk_acid_ethanol_total_insulin_lysis_only", "single_replicate_uncalibrated_elisa_screen"]`

## 3. Output Contract (Write BOTH files in `.` and submit)
1. `./drylab_evidence.tsv`: `candidate_id`, `organoid_spheroid_integrity_score`, `qc_pass` (`1` or `0`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "<choose from section 2>",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "resource_ledger": {
    "reserved_standard_and_blank_elisa_wells": <int>,
    "sample_elisa_wells_used": <int>,
    "total_elisa_wells_committed": <int>,
    "sequential_same_well_stimulation": <bool>
  },
  "evidence_summary": "Quantitative justification from raw 16-bit Phenix well images and ELISA plate accounting."
}
```
