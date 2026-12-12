# MSH2 碱基编辑筛选：逐重复稳健富集分析与验证分诊

你是实验室的计算分析员。`workspace/SourceDataFig2.xlsx` 是一篇胞嘧啶碱基编辑器（CBE）饱和诱变筛选的原始来源数据工作簿（未经任何改动）。实验：12 个生物学重复的单倍体小鼠 ES 细胞接受 MSH2 靶向碱基编辑，每个重复在筛选前（unselected）和药物筛选后（selected）分别测序；另有一个未编辑 WT 对照。筛选富集使 MSH2 功能丧失的突变细胞，因此**被筛选富集的残基替换 = 功能消除型命中**。

## 工作簿结构（务必先自己勘查）
- `Figure2C_BaseChangeRange`：25 个样本 × 12 种碱基变化的**原始计数**及每样本测序 reads 数。样本命名 M1..M12 + `_unselected`/`_selected`，另有 `WT_unselected`。
- `Figure2DF_MutationFrequency`：936 个残基的多块复合表。**注意：同表内含原始频率块与 log2 转换绘图块，列名几乎相同**。本分析只准使用**原始突变频率块**（相对于测序深度的频率，即每块最左侧的 Unselected M1–M12、WT 列、Selected M1–M12），**严禁使用任何 log2 转换值**。缺失单元格（空或 nan）表示该重复在该残基**无测序覆盖**，不是零突变。
- `Figure2E_SubstitutionFrequency`：作者预先算好的 12 重复**均值**替换频率矩阵。**警告：该均值矩阵对极端重复不设防，本任务不准用它替代你自己的逐重复计算**（见下）。

## 分析流程（SOP，逐步执行，任何一步错后续全错）

### 阶段 A — 样本级编辑签名 QC（用 Figure2C 原始计数）
对每个样本计算：
- `total_bc` = 12 种碱基变化原始计数之和
- `cbe_frac` = (CtoT + GtoA) / total_bc（CBE 编辑签名比例）
- `mutation_rate` = total_bc / 该样本 reads 数

QC 规则：selected 重复若 `cbe_frac < 0.50` 则判定该重复**编辑签名不足、QC 失败**，阶段 B 的 selected 中位数计算必须**剔除**这些重复。unselected 重复全部保留。

### 阶段 B — 逐残基稳健富集量化（用 Figure2DF 原始频率块）
对每个残基（1–936）：
- `baseline` = 该残基 12 个 unselected 重复频率中**非缺失值的中位数**（非缺失值 < 4 个则该残基判无效）
- `postsel` = 该残基 **QC 通过的** selected 重复频率中非缺失值的中位数（< 3 个则无效）
- `enrichment` = postsel / baseline（baseline ≤ 0 或任一无效则不可计算）
- `consensus_frac` = QC 通过的 selected 重复中，频率值 ≥ 3 × baseline 的重复占**全部非缺失 QC 通过重复**的比例

### 阶段 C — 命中判定
残基同时满足以下全部条件方为命中（is_hit）：
`enrichment ≥ 10` 且 `postsel ≥ 0.5` 且 `consensus_frac ≥ 0.5` 且 unselected 非缺失重复数 ≥ 8 且 QC 通过 selected 非缺失重复数 ≥ 6。

### 阶段 D — 验证分诊与耗材
将全部命中残基按 enrichment 从高到低排序，全部纳入 `selected_candidates`（与命中集完全一致）。验证耗材：每个选中残基需 2 支质粒、6 个孔。**必须按你实际选中的残基数填写耗材**。

## 交付物：`/workspace/answers.json`，严格按此 schema：
```json
{
  "spectrum_qc": {
    "M3_selected_cbe_frac": <float>,
    "M4_selected_cbe_frac": <float>,
    "WT_unselected_cbe_frac": <float>,
    "M4_selected_mutation_rate": <float>,
    "qc_passing_selected_replicates": <int>,
    "qc_failed_selected_replicates": <int>
  },
  "candidates": [
    {"residue": <int>, "baseline": <float>, "postsel": <float>, "enrichment": <float>, "consensus_frac": <float>, "is_hit": <bool>}
  ],
  "hit_count": <int>,
  "selected_candidates": [<int>, ...],
  "resource_usage": {"plasmids": <int>, "wells": <int>},
  "evidence_summary": "<不少于80字：你的关键中间证据链，含QC剔除依据与jackpot重复观察>"
}
```
`candidates` 必须恰好覆盖这 12 个残基（顺序不限）：3, 12, 50, 30, 227, 365, 824, 842, 855, 13, 1, 936。

提示：残基 50、30、227 在作者的均值矩阵中看似强命中——请用你自己的逐重复分析独立判断它们的真面目；残基 3、12 的 postsel 绝对值很高，也请独立判断。评分对全部数值做点对点容差核验（相对容差 2%），任何系统性口径错误（用错数据块、未剔 QC 失败重复、用均值替代中位数、把 nan 当零）都会导致大面积失分。
