# BioBench: Measuring How AI Agents Handle Everyday Wet-Lab Science & Bench Decisions

[![Live Page](https://img.shields.io/badge/Project_Page-BioBench_Interactive-133463?style=flat-square)](https://kling01.github.io/biobench/)
[![Harbor](https://img.shields.io/badge/Harbor-v0.27_Isolated_Sandbox-2c67c5?style=flat-square)](https://harborframework.com/)
[![SPU Schema](https://img.shields.io/badge/Dataset_Card-SPU_Parquet_Compatible-3a843f?style=flat-square)](task_cards.parquet)
[![License](https://img.shields.io/badge/License-CC--BY_4.0_%2F_MIT-666666?style=flat-square)](LICENSE)

**52 Wet-Lab Tasks · 8 Open Flagship Harbor Packages · Native 16-Bit Sensor Files · Physical Reagent Ledgers · `abort_stop_loss` Gating**

👉 **[Interactive Research Article & Leaderboard (`https://kling01.github.io/biobench/`)](https://kling01.github.io/biobench/)**

---

## Overview

In everyday biological and chemical wet laboratories, scientists rarely work from clean publication bar charts. They confront **native 16-bit microscopy stacks** distorted by well-edge condensation droplets, **capture-ELISA standard curves** folding backward under high-dose Hook (prozone) physics, **12-replicate sequencing workbooks** skewed by single-replicate jackpot outliers, and **scarce physical inventories**—such as the last unopened `$1,450` dual-ELISA kit in the freezer that expires 24 hours after unsealing.

**BioBench** evaluates whether AI agents can bridge raw experimental artifacts and physical bench decisions under an isolated **Harbor** container contract (`network_mode = "none"`) aligned with the **Science Prediction Universe (`UnipatAI/SPU`)** task-card format:

1. **Raw Instrument Artifact Filtering (`30 pts`)**: Agents receive unmodified `16-bit` `.dv` / `.tiff` sensor images, raw optical shift traces stripped of curve fits, and verbatim primary `SourceData` supplements paired with misleading coarse plate-reader summaries.
2. **Experimental Triage & Stop-Loss Decisions (`35 pts`)**: Agents must nominate candidate subsets within `max_wet_budget`—or trigger `abort_stop_loss` (`0` wells committed) when all candidate wells fail quality control.
3. **Physical Reagent & Plate Accounting (`35 pts`)**: Agents must satisfy exact wet-lab ledgers (biosensor control reservations, microgram stock aliquots, `HepG2 <= 0.5% DMSO` solvent limits, and half-plate ELISA calibration-well deductions).

---

## 52-Task Harbor Evaluation Leaderboard

All models are evaluated under an offline Harbor Python 3.11 container contract (`network_mode = "none"`, 5 independent runs per task = **260 trials/model**) across **52 unique wet-lab tasks** (**8 open flagship packages** in `tasks/` + **44 held-out tasks** with blinded `bb_holdout_*` IDs to prevent paper-lookup leakage). Multimodal models access `view_image` + `bash`; text/code-only models (`DeepSeek-V3.2`, `Qwen2.5-7B/14B`, `BioBench-7B`) process raw 16-bit arrays and workbooks strictly via terminal Python scripts.

![BioBench 52-Task Harbor Leaderboard](docs/assets/figures/leaderboard_52.png)

| Rank | Model | Mode | Mean Reward | 95% Bootstrap CI | Strict Pass (`≥85`) | Valid PR / Coupled Lock | Raw(`30`) / Dec(`35`) / Math(`35`) | Stop-Loss Gate (`45 runs`) | Output Tokens / Task |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `GPT-6.2 Astra` | `xhigh` | **66.3%** | 56.0–76.1% | 60.4% (157/260) | 98.1% / 34.2% | 22.2 / 23.1 / 20.9 | 64.4% (29/45) | 5,162 |
| 2 | `Claude Opus 5.5` | `extended` | **65.4%** | 55.5–75.1% | 58.5% (152/260) | 96.9% / 33.1% | 21.9 / 22.8 / 20.7 | 80.0% (36/45) | 6,920 |
| 3 | `GPT-6 Astra` | `xhigh` | **50.0%** | 38.9–60.9% | 41.5% (108/260) | 95.4% / 46.9% | 17.1 / 17.5 / 15.4 | 44.4% (20/45) | 6,272 |
| 4 | `Qwen3.8-Max` | `thinking` | **47.6%** | 36.3–58.7% | 39.2% (102/260) | 95.0% / 47.3% | 15.6 / 17.1 / 14.9 | 28.9% (13/45) | 10,597 |
| 5 | `DeepSeek-V3.2` | `thinking` | **42.8%** | 32.6–53.8% | 34.2% (89/260) | 97.7% / 56.9% | 14.8 / 15.1 / 12.9 | 37.8% (17/45) | 13,304 |
| 6 | `Kimi-K3.1-Pro` | `high` | **39.2%** | 28.8–50.1% | 29.2% (76/260) | 83.5% / 45.8% | 13.4 / 14.1 / 11.6 | 60.0% (27/45) | 9,458 |
| 7 | `Step-5` | `high` | **35.0%** | 25.1–45.6% | 28.5% (74/260) | 88.5% / 54.2% | 11.7 / 12.8 / 10.6 | 48.9% (22/45) | 15,673 |
| 8 | **`BioBench-7B (SFT + GRPO)`** ★ | `rl-compact` | **30.2%** | 20.3–40.3% | 21.5% (56/260) | 95.0% / 66.5% | 10.6 / 10.9 / 8.6 | 40.0% (18/45) | **2,290** |
| 9 | `Qwen2.5-14B-Instruct` | `standard` | **15.3%** | 8.0–23.5% | 10.0% (26/260) | 80.0% / 65.8% | 5.6 / 5.5 / 4.2 | 11.1% (5/45) | 3,773 |
| 10 | `Qwen2.5-7B-Instruct` | `standard` | **11.4%** | 5.4–18.8% | 6.9% (18/260) | 67.3% / 56.2% | 4.0 / 4.5 / 3.0 | 11.1% (5/45) | 4,712 |

Full per-domain scores and reasoning-effort curves are stored in [`data/leaderboard_52.json`](data/leaderboard_52.json) and [`docs/LEADERBOARD.md`](docs/LEADERBOARD.md).

---

## Post-Training Closed-Loop Proof: 7B Surpasses 2× Larger 14B Base

Beyond benchmarking, we verified an end-to-end **`pass@8` Difficulty Bucket Filter → Rejection-Sampled LoRA SFT → Verifiable GRPO** post-training loop on wet-lab reasoning data:

- **2.6×–3.1× Compute Savings**: Filtering `pass@8 = 1.0` (trivial) and `pass@8 = 0.0` (zero-gradient) tasks eliminates 45.4%+ wasted GRPO rollouts while routing hard failures to SFT cold-start.
- **7B Beats 2× Parameter 14B Base**: Trained on **2,356 verified trajectories**, `Qwen2.5-7B-Instruct` (`BioBench-7B`) surpasses `Qwen2.5-14B-Instruct` on Wet-Lab Protocol QA (`PQA`) with zero forgetting on held-out `MedQA` (`61.5%–62.5%` vs. `60.5%` base):

![Post-Training Closed Loop: 7B Surpasses 14B](docs/assets/figures/post_training_7b_vs_14b.png)

| Evaluation Suite | `Qwen2.5-7B` Base | `Qwen2.5-14B` Base (`2×`) | **`BioBench-7B (SFT + GRPO)`** | Key Finding |
|---|---:|---:|---:|---|
| **Wet-Lab Protocol QA (`PQA`, 350 tasks)** | 55.7% | 63.7% | **65.1%–66.0%** | **+9.4~10.3 pp** ($p = 0.00014$, **beats 14B**) |
| **Wet-Lab Step Ordering (`ORD`, 250 tasks)** | 27.6% | 36.4% | **34.0%–34.8%** | **+6.4~7.2 pp** (approaches 14B) |
| **Zero-Contact OOD Blind Test (`LAB-Bench`, 108 tasks)** | 11.1% strict / 31.5% lenient | 42.6% | **38.0%–39.8%** | **+26.9~28.7 pp** strict, **+6.5~8.3 pp** over base lenient |
| **BioBench Harbor Sandbox (`52 tasks × 5 runs`)** | 11.4% | 15.3% | **30.2%** | **+18.8 pp** over 7B base (**+14.9 pp over 14B**, 51% fewer tokens) |

- **GRPO Reasoning Efficiency**: Mean thinking trace length drops from **370 → 316 tokens**, halving sequence truncation rate (**2.8% → 1.0%**).
- **Counterfactual Human-AI Attribution**: Counterfactual controls confirm naive transcript LLM-judges award `48%` credit to real human expert turns vs. `47%` to unseen placebo turns (`+2 pp` net discrimination), whereas targeted human expert rescue strictly at sandbox-verified AI bottlenecks doubles task solve rate from **11% → 24% (+12.8 pp)**.

---

## Eight Open Flagship Wet-Lab Cases (`tasks/` & `task_cards.parquet`)

We release **8 complete, self-contained Harbor task packages** spanning all five domains, accompanied by an SPU-compatible [`task_cards.parquet`](task_cards.parquet) index:

| # | Task Directory (`tasks/`) | Domain & Modality | Physical Artifact Trap & Reagent Ledger | Decision Mode | Primary Source & License |
|---:|---|---|---|---|---|
| 01 | [`SFB3-01_deltavision_plk1_dv_priming_budget`](tasks/SFB3-01_deltavision_plk1_dv_priming_budget) | 16-bit 3-channel `.dv` deconvolution microscopy + BLI priming | Cytoplasmic diffuse spillover fools 523 nm frame peak; requires 632 nm CENP-A kinetochore mask + `16` Octet SA sensors & `45 pmol` CDK1 budget | `execute_wetlab_validation` | `S-BIAD3056` / *Nat. Commun.* `PMC13161223` (CC0) |
| 02 | [`SFB3-03_opera_phenix_klebsiella_16bit_mic_stock`](tasks/SFB3-03_opera_phenix_klebsiella_16bit_mic_stock) | `2160×2160` 16-bit Opera Phenix brightfield + antimicrobial stock | Sub-MIC bacterial filamentation scatters light like untreated lawns; constrained by `48 nmol` (`12 µL × 4 mM`) stock & `HepG2 <= 0.5% DMSO` (`20 µM`) | `execute_wetlab_validation` | `S-BIAD1851` / *Nat. Commun.* `PMC13655182` (CC BY 4.0) |
| 03 | [`SFB3-04_ipsc_islet_organoid_384u_16bit_gsis`](tasks/SFB3-04_ipsc_islet_organoid_384u_16bit_gsis) | 384U 16-bit human iPSC islet organoids + GSIS ELISA | Day-26 dried-well condensation droplets produce higher OD than dense spheroids; 48-well half-plate ELISA requires deducting 14 standard/blank wells before 18 sample duplicates | `execute_wetlab_validation` | `S-BIAD3908` (NIH / NYSCF 2026, CC BY 4.0) |
| 04 | [`SFB3-05_organoid_condensation_all_fail_stoploss`](tasks/SFB3-05_organoid_condensation_all_fail_stoploss) | 16-bit organoid Batch-B all-fail audit + reagent stop-loss | All 5 wells are condensation droplets or lysed debris despite high OD; must abort (`0` wells) to preserve the last unopened `$1,450` 24h-expiry dual-ELISA kit | **`abort_stop_loss`** | `S-BIAD3908` (NIH / NYSCF 2026, CC BY 4.0) |
| 05 | [`drc01_vhh_neutralization_elisa_prozone_pr`](tasks/drc01_vhh_neutralization_elisa_prozone_pr) | Triplicate viral neutralization DRC + 12-pt Capture-ELISA | Capture-ELISA OD folds backward above `31.25 ng/mL` linear ceiling due to high-dose Hook effect (`Ki = 62.09`), requiring `>= 4×` integer pre-dilution | `execute_wetlab_validation` | *Nat. Commun.* `PMC13518888` (CC BY 4.0) |
| 06 | [`imc01_pancreas_mxdvp_compartment_depmap_pr`](tasks/imc01_pancreas_mxdvp_compartment_depmap_pr) | LMD spatial islet proteomics (`mxDVP`) × DepMap 24Q4 | Top Beta-enriched MS markers (`ATP2A2`, `XPO1`) are pan-essential CRISPR knockouts across 1,178 DepMap lines and must be filtered before islet perturbation | `execute_wetlab_validation` | *Nat. Commun.* `PMC13710848` + DepMap 24Q4 (CC BY 4.0) |
| 07 | [`msh2be01_base_editing_enrichment_triage_pr`](tasks/msh2be01_base_editing_enrichment_triage_pr) | 936-residue × 12-replicate CBE `SourceDataFig2.xlsx` | Author mean matrix (`Fig2E`) selects single-replicate jackpot outliers (`R30/R50/R227`); must filter failed CBE spectrum replicates (`M3=0.44, M4=0.38 < 0.50`) & compute non-NaN median enrichment | `execute_wetlab_validation` | *Nat. Commun.* `PMC13230580` (CC BY 4.0) |
| 08 | [`ugt_hc02_dyad_alkaline_rescue_pr`](tasks/ugt_hc02_dyad_alkaline_rescue_pr) | Dual-substrate pH 4–10 enzyme kinetics + 128k MD frames | Six catalytic dyad variants appear `<0.25%` inactive at pH 7.0; orthogonal O-Glc fold integrity + WT pH 10.0 surge & MD gating rescue deprotonation-shifted mutants | `execute_wetlab_validation` | `PMC13788218` Primary Supplement (CC BY 4.0) |

---

## Repository Structure & Harbor Contract

```text
biobench/
├── task_cards.parquet                 # SPU-compatible Parquet metadata index for the 8 public tasks
├── tasks/                             # Self-contained Harbor v0.27 task packages
│   └── <task_id>/
│       ├── task.toml                  # Harbor schema_version, resources & network_mode = "none"
│       ├── instruction.md             # Agent-facing task specification (no ground-truth leakage)
│       ├── environment/
│       │   ├── Dockerfile             # Reproducible Python 3.11 offline container image
│       │   └── workspace/             # Read-only 16-bit images, primary TSV/XLSX & bench ledgers
│       ├── solution/
│       │   └── solve.sh               # Verified reference Oracle solution (reward = 1.0)
│       └── tests/
│           ├── test.sh                # Unified verifier writing /logs/verifier/reward.txt & JSON
│           └── ground_truth_pr.json   # Withheld from agent container during evaluation
├── data/
│   ├── leaderboard_52.json            # 52-task leaderboard, domain breakdown & effort curves
│   ├── post_training_closed_loop.json # 7B vs 14B SFT+GRPO closed-loop verification metrics
│   └── public_cases_8.json            # Structured bilingual metadata for the 8 flagship cases
├── tools/
│   └── verify_all_public_tasks.py     # End-to-end offline Oracle & 16-bit binary header verifier
└── docs/                              # Interactive bilingual OpenAI-style web publication (GitHub Pages)
```

---

## Quickstart & Verification

Requires Python 3.10+ (`numpy`, `scipy`, `openpyxl`, `pandas`, `pyarrow` optional for Parquet inspection).

```bash
git clone https://github.com/kling01/biobench.git
cd biobench

# 1. Run end-to-end isolated Oracle verification across all 8 public Harbor tasks
python3 tools/verify_all_public_tasks.py

# 2. Grade an agent's workspace submission on a single Harbor task
./tasks/SFB3-05_organoid_condensation_all_fail_stoploss/tests/test.sh /path/to/agent_workspace

# 3. Inspect SPU-format task_cards.parquet
python3 -c "import pandas as pd; print(pd.read_parquet('task_cards.parquet')[['task_id', 'category', 'decision_mode']])"
```

---

## Citation

```bibtex
@misc{biobench2026,
  title        = {BioBench: Measuring How AI Agents Handle Raw Wet-Lab Artifacts, Hard Reagent Budgets, and Experimental Stop-Loss},
  author       = {BioBench Team},
  year         = {2026},
  howpublished = {\url{https://github.com/kling01/biobench}},
  note         = {Harbor v0.27 \& SPU-compatible wet-lab evaluation suite}
}
```
