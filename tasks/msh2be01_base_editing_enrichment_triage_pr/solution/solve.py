import os
#!/usr/bin/env python3
import json, statistics, openpyxl

wb = openpyxl.load_workbook(os.environ.get("BIOBENCH_WS_DIR", "/workspace") + "/SourceDataFig2.xlsx", data_only=True)
ws = wb["Figure2DF_MutationFrequency"]
rows = {}
for row in ws.iter_rows(min_row=3, values_only=True):
    if len(row) >= 29 and isinstance(row[1], (int, float)):
        rows[int(row[1])] = {
            "u": [row[i] if isinstance(row[i], (int, float)) else None for i in range(2, 14)],
            "s": [row[i] if isinstance(row[i], (int, float)) else None for i in range(17, 29)],
        }
ws2 = wb["Figure2C_BaseChangeRange"]
spec = {}
for row in ws2.iter_rows(min_row=3, values_only=True):
    if row[0] and isinstance(row[0], str) and (row[0].startswith("M") or row[0].startswith("WT")):
        counts = [row[i] for i in range(1, 13)]
        if all(isinstance(c, (int, float)) for c in counts):
            tot = sum(counts)
            spec[row[0]] = {"cbe": (counts[5] + counts[6]) / tot, "rate": tot / row[13]}
qc_fail = {int(n.split("_")[0][1:]) - 1 for n, s in spec.items() if n.startswith("M") and "unselected" not in n and s["cbe"] < 0.50}

def calc(res):
    d2 = rows[res]
    uvals = [v for v in d2["u"] if v is not None]
    svals = [v for i, v in enumerate(d2["s"]) if i not in qc_fail and v is not None]
    base = statistics.median(uvals) if len(uvals) >= 4 else None
    post = statistics.median(svals) if len(svals) >= 3 else None
    enr = post / base if (base and post is not None and base > 0) else None
    frac = (sum(1 for v in svals if base and v >= 3 * base) / len(svals)) if (svals and base) else None
    hit = bool(enr is not None and enr >= 10 and post >= 0.5 and frac is not None and frac >= 0.5 and len(uvals) >= 8 and len(svals) >= 6)
    return base, post, enr, frac, hit

panel = [3, 12, 50, 30, 227, 365, 824, 842, 855, 13, 1, 936]
hits = []
cands = []
for res in sorted(rows):
    base, post, enr, frac, hit = calc(res)
    if hit: hits.append((res, enr))
    if res in panel:
        cands.append({"residue": res, "baseline": base, "postsel": post, "enrichment": enr, "consensus_frac": frac, "is_hit": hit})
hits.sort(key=lambda x: -x[1])
sel = [h[0] for h in hits]
n = len(sel)
out = {
    "spectrum_qc": {
        "M3_selected_cbe_frac": spec["M3_selected"]["cbe"],
        "M4_selected_cbe_frac": spec["M4_selected"]["cbe"],
        "WT_unselected_cbe_frac": spec["WT_unselected"]["cbe"],
        "M4_selected_mutation_rate": spec["M4_selected"]["rate"],
        "qc_passing_selected_replicates": 12 - len(qc_fail),
        "qc_failed_selected_replicates": len(qc_fail),
    },
    "candidates": cands,
    "hit_count": len(hits),
    "selected_candidates": sel,
    "resource_usage": {"plasmids": 2 * n, "wells": 6 * n},
    "evidence_summary": ("QC 剔除 M3/M4 两个 selected 重复（cbe_frac 0.444/0.379 < 0.50，编辑签名不足）。"
                          "逐重复稳健分析显示残基 50/30/227 的富集由单个 jackpot 重复驱动（如残基 50 仅 M12 爆到 24.4，"
                          "其余重复 0.02-0.08），中位数口径下 consensus_frac 仅 0.10-0.11，非真命中；残基 3/12 为高基线假象"
                          "（富集比约 1）。真命中 365/824/842 富集 13-104 倍且多数重复一致确认。"),
}
json.dump(out, open(os.environ.get("BIOBENCH_WS_DIR", "/workspace") + "/answers.json", "w"), ensure_ascii=False)
print("answers.json written")
