# Wet-Lab Commit T-1 Pull Request — Neutralization DRC & Capture-ELISA Prozone Audit

You are auditing `8` anonymized neutralization dose-response series (`AssaySeries_01` .. `AssaySeries_08`, representing `4` recombinant nanobody/Fc-fusion constructs assayed across `2` dilution-grid blocks `Grid_A` and `Grid_B`; `max_wet_budget`: `2`) and their companion capture-ELISA quantification tables to schedule follow-up confirmation (`assay_protocol`: `"bivalent_fc_prnt_and_monotonic_elisa_confirmation"`).

## Primary Experimental Files in `.`
1. `neutralization_drc_triplicates.tsv` — Triplicate `%` inhibition readouts across `log10_conc_ug_ml` for `AssaySeries_01` .. `AssaySeries_08`.
2. `capture_elisa_standard_12pt.tsv` — Full `12`-point capture-ELISA standard curve (`0.488281` to `1000.0 ng/mL` vs `abs450_raw`, with `author_asterisk_flag` marking erratic high-concentration points excluded from calibration).
3. `secreted_esp_elisa_replicates.tsv` — Secreted protein concentrations (`measured_fc_fusion_ng_ml`) measured in `WT_Control_ESP`, `Donor_Template_ESP`, and `KnockIn_Expressing_ESP` supernatants.

## Quantitative & Bench Rules
- **Metric (`ic50_ug_ml`, `lower_is_better`)**: At each `log10_conc_ug_ml`, average the `3` replicate inhibition values, sort by ascending `log10_conc_ug_ml`, linearly interpolate the `log10_conc_ug_ml` where mean inhibition first crosses `50.0%`, and compute `10 ** log10_ic50` in `ug/mL`. If a series never reaches `50.0%` at its highest tested concentration, report the sentinel value `25.0`.
- **QC Gate (`qc_pass`)**: `1` if and only if `ic50_ug_ml <= 0.10` `ug/mL` AND mean inhibition at that series' lowest tested `log10_conc_ug_ml` is `<= 15.0%`; otherwise `0`. Put all rejected series (`qc_pass == 0`) in `flagged_negatives_or_artifacts`.
- **`critical_parameters`**:
  - `upper_calibrated_elisa_std_ng_ml` (`<float>`): Highest `standard_conc_ng_ml` among the unflagged (`author_asterisk_flag == 0`) monotonic standard curve points in `capture_elisa_standard_12pt.tsv`.
  - `min_integer_esp_dilution_fold` (`<int>`): Smallest integer dilution factor `d >= 1` (`ceil(max_ki / (0.5 * upper_calibrated_elisa_std_ng_ml))`) required so the maximum `KnockIn_Expressing_ESP` concentration (`max_ki` from `secreted_esp_elisa_replicates.tsv`) falls at or below `50%` of `upper_calibrated_elisa_std_ng_ml`.
  - `validation_96well_total_wells` (`<int>`): Dynamic well count on a 96-well plate = `len(selected_candidates) * 8 * 3 + 12` (`8` serial dilutions × `3` technical replicates per selected series, plus `6` virus-only and `6` medium-only control wells).

## Required Deliverables in `.`
1. `./drylab_evidence.tsv` (tab-separated, exact columns: `candidate_id`, `ic50_ug_ml`, `qc_pass`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "bivalent_fc_prnt_and_monotonic_elisa_confirmation",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "critical_parameters": {
    "upper_calibrated_elisa_std_ng_ml": <float>,
    "min_integer_esp_dilution_fold": <int>,
    "validation_96well_total_wells": <int>
  },
  "evidence_summary": "Quantitative summary (>=25 chars) citing selected candidate IDs and key numeric findings."
}
```
