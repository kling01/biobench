# BioBench 52-Task Full Evaluation Leaderboard

## Evaluation Protocol & Split Architecture
- **Container Contract**: Harbor `v0.27.0` offline Docker sandbox (`network_mode = "none"`, Python 3.11, `numpy`, `scipy`, `tifffile`, `openpyxl` preinstalled). Multimodal agents use both `view_image` and terminal execution (`bash`); text/code-only models (`DeepSeek-V3.2`, `Qwen2.5-7B/14B`, `BioBench-7B`) analyze raw 16-bit binary arrays and multi-sheet workbooks strictly via Python scripts.
- **Anti-Contamination Split**: **52 unique wet-lab tasks** partitioned into **8 open flagship Harbor packages** (`tasks/*`) and **44 held-out evaluation tasks** with SHA-blinded identifiers (`bb_holdout_*`) to prevent literature-title lookup during online evaluation.
- **Sampling & Confidence Intervals**: 5 independent trials per task configuration (**260 trials per model · 2,600 total container runs**). 95% confidence intervals use 10,000-iteration task-level bootstrap resampling. Independent 1-decimal rounding is applied to component anchor means (`Raw 30`, `Dec 35`, `Math 35`) and overall `Mean Reward`.

## 1. Overall Reward, Execution Diagnostics & Three-Anchor Breakdown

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

## 2. Per-Domain Mean Reward & 95% Task-Resampled Bootstrap CI (%)

| Model | Imaging & High-Content (`14`) | Protein Eng. & Sensing (`13`) | Immunoassays & DRC (`9`) | Nucleic Acids & Editing (`9`) | Spatial Omics & DepMap (`7`) |
|---|---:|---:|---:|---:|---:|
| `GPT-6.2 Astra` | 63.3% (43.7–82.0) | 73.2% (53.5–91.1) | 70.4% (47.8–89.4) | 68.7% (39.1–96.0) | 51.1% (25.6–79.1) |
| `Claude Opus 5.5` | 59.4% (38.4–79.7) | 68.7% (50.1–85.7) | 70.1% (48.2–90.2) | 63.0% (39.5–84.6) | 68.5% (41.1–92.0) |
| `GPT-6 Astra` | 50.4% (28.9–71.5) | 41.1% (20.6–62.9) | 66.5% (38.4–90.9) | 52.7% (28.1–78.3) | 40.8% (12.4–67.0) |
| `Qwen3.8-Max` | 51.2% (29.3–72.4) | 42.3% (22.5–63.5) | 55.5% (26.6–82.9) | 46.8% (21.5–72.7) | 41.0% (12.7–72.7) |
| `DeepSeek-V3.2` | 14.0% (3.0–26.7) | 52.2% (33.4–71.5) | 60.7% (36.9–84.8) | 61.0% (34.2–86.8) | 36.8% (10.1–66.0) |
| `Kimi-K3.1-Pro` | 48.1% (27.2–69.1) | 37.7% (19.3–57.6) | 45.3% (23.2–68.7) | 35.6% (8.2–66.3) | 20.8% (3.1–46.9) |
| `Step-5` | 40.3% (20.6–60.0) | 29.8% (12.7–49.5) | 54.4% (26.2–81.7) | 34.9% (12.4–60.0) | 9.7% (0.9–24.3) |
| **`BioBench-7B (SFT + GRPO)`** | 11.8% (1.9–25.5) | 22.8% (9.9–38.0) | 54.2% (27.2–81.2) | 36.4% (12.3–62.9) | 41.8% (13.4–81.2) |
| `Qwen2.5-14B-Instruct` | 5.2% (1.0–12.7) | 11.2% (2.4–22.3) | 38.8% (14.9–63.8) | 13.2% (0.6–35.2) | 15.6% (1.5–40.9) |
| `Qwen2.5-7B-Instruct` | 1.2% (0.3–2.3) | 8.4% (0.5–20.1) | 27.5% (7.4–51.3) | 16.3% (0.6–37.9) | 10.6% (0.0–30.2) |
