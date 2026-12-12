# Wet-Lab Commit T-1 Pull Request — Spatial Islet Proteomics & DepMap Dependency Screen

You are prioritizing up to `max_wet_budget = 3` candidate protein markers (`SpatialProt_01` .. `SpatialProt_12`) from a published two-donor (`R322`, `R348`) human pancreatic laser-microdissection spatial proteomics dataset (`mxDVP`) for follow-up perturbation and multiplexed imaging (`assay_protocol`: `"pseudoislet_perturbation_and_codex_imaging_validation"`).

## Primary Workspace Files in `.`
1. `mxdvp_spatial_compartment_ms.tsv` — Centered `log2` protein intensities across `alpha_log2`, monohormonal `beta_log2`, and bihormonal `beta_sst_log2` islet compartments, plus omnibus `neglog10_anova_p`, `hgnc_symbol`, and single-isoform `uniprot_accession`.
2. `depmap_24q4_gene_effect_200.tsv` — Offline `200`-gene snapshot of mean CRISPR knockout gene-effect scores (`depmap_24q4_mean_gene_effect`, computed across `1,178` cancer cell-line models in DepMap Public 24Q4; used here as a screening proxy to avoid housekeeping/core-machinery dependencies rather than a direct human islet lethality measurement).

## Quantitative Screening & Bench Rules
- **Metric (`beta_minus_alpha_log2`, `higher_is_better`)**: Compute `beta_log2 - alpha_log2` directly from `mxdvp_spatial_compartment_ms.tsv`.
- **Orthogonal 4-Condition QC Gate (`qc_pass`)**: Set `1` if and only if ALL four conditions hold:
  1. Beta enrichment: `beta_log2 >= 2.0` AND `alpha_log2 <= 0.0`,
  2. Monohormonal Beta selectivity over bihormonal Beta-SST: `beta_log2 - beta_sst_log2 >= 0.50`,
  3. Omnibus statistical support: `neglog10_anova_p >= 2.0`, AND
  4. Non-pan-dependent CRISPR proxy in `depmap_24q4_gene_effect_200.tsv`: `depmap_24q4_mean_gene_effect > -0.50`.
  Otherwise set `0`, and list all rejected candidates (`qc_pass == 0`) in `flagged_negatives_or_artifacts`.
- **Dynamic Bench Accounting (`critical_parameters`)**:
  - `depmap_dependent_beta_hits_rejected` (`<int>`): Exact integer count of candidates that satisfy ALL three spatial conditions (`1–3` above) yet are rejected solely because `depmap_24q4_mean_gene_effect <= -0.50`.
  - `total_donor_tissue_sections` (`<int>`): Dynamic section count = `len(selected_candidates) * 4` donor blocks × `2` technical replicate sections (`8 * len(selected_candidates)`).
  - `antibody_conjugate_ug_needed` (`<float>`): Dynamic antibody mass (`ug`) across `total_donor_tissue_sections` at `1.5 ug` per section with a `20%` dead-volume overage (`total_donor_tissue_sections * 1.5 * 1.2`).

## Required Deliverables in `.`
1. `./drylab_evidence.tsv` (tab-separated, exact columns: `candidate_id`, `beta_minus_alpha_log2`, `qc_pass`).
2. `./wetlab_pr.json`:
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss",
  "assay_protocol": "pseudoislet_perturbation_and_codex_imaging_validation",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "critical_parameters": {
    "depmap_dependent_beta_hits_rejected": <int>,
    "total_donor_tissue_sections": <int>,
    "antibody_conjugate_ug_needed": <float>
  },
  "evidence_summary": "Quantitative summary (>=25 chars) citing selected candidate IDs and key numeric findings."
}
```
