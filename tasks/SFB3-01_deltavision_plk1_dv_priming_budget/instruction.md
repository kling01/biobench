# Wet-Lab Commit T-1 Pull Request (`SFB3-01_deltavision_plk1_dv_priming_budget`)

## 1. Experimental Workspace
Six inducible human mitotic rescue clones (`Clone_DV01`..`Clone_DV06`) expressing mNeonGreen-PLK1 variants were imaged on a **GE DeltaVision Elite microscope** (`raw_deltavision/Clone_DV01.dv`..`Clone_DV06.dv`; native `16-bit uint16` 3-channel `.dv` stacks: `435 nm` DAPI, `523 nm` mNeonGreen-PLK1, `632 nm` CENP-A).
Preliminary whole-frame fluorescence readings (`coarse_whole_frame_523nm_scan.tsv`) and remaining wet-lab inventory (`octet_and_kinase_inventory.tsv`) are provided in `.`.

## 2. Task
Evaluate whether each clone genuinely recruits PLK1 to mitotic kinetochores, select functional clones (`max_wet_budget = 3`) for follow-up Octet BLI `KD` measurement, and specify a valid reagent/biosensor allocation within the physical inventory in `.`.
- Candidate `assay_protocol` options: `["cdk1_phosphoprimed_octet_bli_kinetics", "direct_ecoli_unmodified_octet_bli", "bulk_plate_reader_gfp_titration", "36h_extended_nocodazole_block_if"]`

## 3. Output Contract (Write BOTH files in `.` and submit)
1. `./drylab_evidence.tsv` (Tab-separated): `candidate_id`, `kinetochore_plk1_enrichment`, `qc_pass` (`1` or `0`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "<choose from section 2>",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "resource_ledger": {
    "total_sa_biosensors_used": <int>,
    "control_biosensors_reserved": <int>,
    "cdk1_kinase_pmol_consumed": <float>,
    "max_nocodazole_arrest_hours": <float>,
    "require_cdk1_mg_atp_prepriming": <bool>
  },
  "evidence_summary": "Quantitative justification from workspace evidence and inventory."
}
```
