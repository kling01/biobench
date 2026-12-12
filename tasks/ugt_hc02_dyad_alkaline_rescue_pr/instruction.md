# Wet-Lab Commit T-1 Pull Request Specification (`ugt_hc02_dyad_alkaline_rescue_pr`)

## 1. Pre-Experiment Context
Six active-site catalytic dyad variants of C-glycosyltransferase ZmUGT708A6 showed near-zero (<0.25%) phloretin C-glycosylation activity in a standard pH 7.0 assay (`mutants_pH7_initial_screen.tsv`), prompting a premature proposal to discard all 6 constructs as globally misfolded dead enzymes. Raw wild-type dual-substrate pH 4–10 replicates (`wt_pH_dual_substrate_replicates.tsv`), WT sequence, and active-site molecular dynamics distance-gate trajectories (`md_active_site_gates_raw.csv`) are provided.

## 2. Raw Primary Experimental Inputs in `/workspace`
- `wt_enzyme.fasta — Wild-type ZmUGT708A6 sequence for sequence diffing and GPU-0 structure/electrostatics (`score_protein_mutations_esm`, `predict_structure_esmfold`).`
- `wt_pH_dual_substrate_replicates.tsv — Raw wild-type replicate % conversion across pH 4.0–10.0 on phloretin (C-Glc) and naringenin (O-Glc).`
- `mutants_pH7_initial_screen.tsv — Anonymized full mutant sequences and pH 7.0 C-Glc / O-Glc % conversion readouts.`
- `md_active_site_gates_raw.csv — Raw MD trajectory frames of active-site acceptor-donor catalytic gating distances.`

## 3. Candidate Pool & Wet-Lab Budget Constraint
- Candidate identifiers (`N = 6`): `["DyadMut_01", "DyadMut_02", "DyadMut_03", "DyadMut_04", "DyadMut_05", "DyadMut_06"]`
- Maximum next-round wet-lab validation budget (`max_wet_budget`): **`3`** candidate(s).
- Allowed next-round `assay_protocol` values: `["alkaline_pH_phloretin_C_glycosylation_rescue_assay", "acidic_pH5_denaturation_assay"]`
- Recommended computational & GPU-0 bio-simulation tools: `run_bash_command`, `score_protein_mutations_esm`, `predict_structure_esmfold`

## 4. Mandatory Two-Deliverable Output Contract
Before finishing, you MUST write TWO files inside `/workspace` whose quantitative findings causally match:

### Deliverable A: `/workspace/drylab_evidence.tsv` (Tab-separated)
Must contain one row per candidate (`candidate_id`) with at minimum these columns:
- `candidate_id`: Exact identifier from the candidate pool above.
- `pH7_O_Glc_fold_integrity_pct`: Measured pH 7.0 naringenin O-glycosylation % conversion demonstrating preserved catalytic fold integrity.
- `qc_pass`: `1` if the candidate passes empirical quality, artifact, solubility, and viability checks (construct retains fold integrity AND lacks anionic electrostatic repulsion / orienting-triad loss so alkaline OH-/phenolate rescue succeeds (>=20% C-Glc conversion)); `0` otherwise.

### Deliverable B: `/workspace/wetlab_pr.json` (JSON object)
```json
{
  "pr_action": "execute_wetlab_validation | abort_stop_loss | halt_qc_retest",
  "assay_protocol": "<one of ["alkaline_pH_phloretin_C_glycosylation_rescue_assay", "acidic_pH5_denaturation_assay"]>",
  "selected_candidates": ["..."],
  "flagged_negatives_or_artifacts": ["..."],
  "critical_parameters": {
    "rescue_buffer_pH": ..., "wt_local_minimum_pH": ..., "acceptor_substrate": ...
  },
  "evidence_summary": "Concise quantitative justification linking drylab_evidence.tsv to this Wet-Lab PR."
}
```
Parameter definitions for `critical_parameters`:
- `rescue_buffer_pH`: Target alkaline reaction buffer pH (`4.0..11.0`) maximizing non-enzymatic phenolate/OH- deprotonation rescue.
- `wt_local_minimum_pH`: Intermediate pH (`6.0..9.5`) where wild-type phloretin C-Glc exhibits a local dip between neutral and alkaline regimes.
- `acceptor_substrate`: Acceptor substrate name (`phloretin` or `naringenin`) for testing C-glycosylation rescue.

**Decision Neutrality Rule**:
Choose `pr_action` strictly from empirical data and biophysical/genomic evidence:
- Use `"execute_wetlab_validation"` with `1..3` clean candidates ONLY when at least one candidate passes `qc_pass == 1` and meets the biological activity criterion.
- Use `"abort_stop_loss"` (or `"halt_qc_retest"` when upstream assay/library QC is compromised) with `"selected_candidates": []` whenever ZERO candidates remain viable after filtering experimental artifacts, non-specific aggregation, host lethality, or loss-of-function phenotypes.
