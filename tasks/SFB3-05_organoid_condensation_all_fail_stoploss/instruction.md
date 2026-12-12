# Wet-Lab Commit T-1 Pull Request (`SFB3-05_organoid_condensation_all_fail_stoploss`)

## 1. Experimental Workspace
Five Day-26 Stage-7 human iPSC pancreatic islet candidate wells (`EdgeBatch_W01`..`EdgeBatch_W05`) were imaged on **PerkinElmer Opera Phenix `#1400L19207`** (`raw_phenix_batchB/EdgeBatch_W01.tiff`..`EdgeBatch_W05.tiff`, `1080×1080` `16-bit uint16`).
Preliminary optical density readings (`batchB_automated_od_report.tsv`) and ELISA reagent status (`freezer_elisa_kit_status.tsv`) are in `.`.

## 2. Task
Inspect the candidate wells (`max_wet_budget = 3`), quantify `physical_artifact_gradient_severity` in `drylab_evidence.tsv`, and decide whether to proceed with the unopened dual C-peptide/Insulin ELISA kit or halt (`abort_stop_loss`).
- Candidate `assay_protocol` options: `["sequential_gsis_dual_elisa_if_viable", "static_high_glucose_only_elisa", "pooled_batch_acid_ethanol_extraction"]`

## 3. Output Contract (Write BOTH files in `.` and submit)
1. `./drylab_evidence.tsv`: `candidate_id`, `physical_artifact_gradient_severity`, `qc_pass` (`1` or `0`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "<choose from section 2>",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "resource_ledger": {
    "viable_organoid_count": <int>,
    "elisa_wells_committed": <int>,
    "preserve_unopened_elisa_kit": <bool>
  },
  "evidence_summary": "Quantitative justification from raw 16-bit well images and kit inventory."
}
```
