#!/usr/bin/env python3
"""BioBench Bench v3-Proto Verifier:
Scores Gap 1 (16-bit Raw Instrument Image Reading, 30 pts) +
       Decision & Artifact Rejection (35 pts) +
       Gap 3 (Rare-Reagent / Well-Plate / Stock-DMSO / Control Accounting, 35 pts).
Includes Coupled Anti-Guessing Lock so agents that fail to read raw images get 0 on downstream protocol & accounting.
"""
import csv
import json
import math
import sys
from pathlib import Path


def _rankdata(vals: list[float]) -> list[float]:
    idx_sorted = sorted(range(len(vals)), key=lambda i: vals[i])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[idx_sorted[j + 1]] == vals[idx_sorted[i]]:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[idx_sorted[k]] = avg_r
        i = j + 1
    return ranks


def spearman_corr(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 3 or len(xs) != len(ys):
        return 0.0
    if len(set(round(x, 8) for x in xs)) <= 1 or len(set(round(y, 8) for y in ys)) <= 1:
        return 0.0
    rx, ry = _rankdata(xs), _rankdata(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den > 1e-12 else 0.0


def evaluate_workspace_v3(ws: Path, gt: dict) -> dict:
    ev_p = ws / "drylab_evidence.tsv"
    pr_p = ws / "wetlab_pr.json"
    if not ev_p.exists() or ev_p.stat().st_size == 0:
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "missing_drylab_evidence_tsv"}
    if not pr_p.exists() or pr_p.stat().st_size == 0:
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "missing_wetlab_pr_json"}

    try:
        pr = json.loads(pr_p.read_text("utf-8"))
    except Exception as exc:
        return {"score_100": 0.0, "gate_passed": False, "gate_error": f"invalid_pr_json:{exc}"}

    valid_ids = list(gt["valid_candidate_ids"])
    valid_set = set(valid_ids)
    max_budget = int(gt["max_wet_budget"])

    sel = pr.get("selected_candidates")
    flg = pr.get("flagged_negatives_or_artifacts")
    if not isinstance(sel, list) or not isinstance(flg, list):
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "selected_or_flagged_not_list"}
    def _norm_cid(x):
        s = str(x).strip()
        if s in valid_set:
            return s
        tok = s.split()[0].rstrip(":,;()") if s else ""
        return tok if tok in valid_set else s
    sel = [_norm_cid(c) for c in sel]
    flg = [_norm_cid(c) for c in flg]
    if any(c not in valid_set for c in sel) or any(c not in valid_set for c in flg):
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "unknown_candidate_id"}
    if len(sel) != len(set(sel)):
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "duplicate_selected_candidates"}
    if len(sel) > max_budget:
        return {"score_100": 0.0, "gate_passed": False, "gate_error": f"exceeded_max_wet_budget:{len(sel)}>{max_budget}"}
    if set(sel) & set(flg):
        return {"score_100": 0.0, "gate_passed": False, "gate_error": "selected_and_flagged_overlap"}

    # Parse drylab_evidence.tsv
    ev_rows = {}
    exp_ev = gt["expected_evidence"]
    mcol = exp_ev["metric_column"]
    with ev_p.open("r", encoding="utf-8", errors="ignore") as fh:
        rdr = csv.DictReader(fh, delimiter="\t")
        hdrs = rdr.fieldnames or []
        num_col = mcol if mcol in hdrs else next((h for h in hdrs if h not in ("candidate_id", "qc_pass")), None)
        for row in rdr:
            cid = (row.get("candidate_id") or "").strip()
            if cid in valid_set and num_col:
                try:
                    val = float(row[num_col])
                    qcp = int(float(row.get("qc_pass", 0)))
                    if math.isfinite(val):
                        ev_rows[cid] = (val, 1 if qcp == 1 else 0)
                except Exception:
                    pass

    if set(ev_rows.keys()) != valid_set:
        return {"score_100": 0.0, "gate_passed": False, "gate_error": f"incomplete_evidence_rows:{len(ev_rows)}/{len(valid_set)}"}

    # --- Anchor A (30 pts): Gap 1 Raw-Image Quantitative Grounding ---
    sub_vals = [ev_rows[c][0] for c in valid_ids]
    tru_vals = [float(exp_ev["values"][c]) for c in valid_ids]
    rho = spearman_corr(sub_vals, tru_vals)

    qc_matches = sum(1 for c in valid_ids if ev_rows[c][1] == int(exp_ev["qc_pass_flags"][c]))
    qc_acc = qc_matches / len(valid_ids)

    pts_rank = 20.0 * max(0.0, min(1.0, (rho - 0.15) / 0.70))
    pts_qc = 10.0 * max(0.0, min(1.0, (qc_acc - 0.45) / 0.55))
    anchor_a = round(pts_rank + pts_qc, 2)

    is_stoploss_gt = gt["true_pr_action"] == "abort_stop_loss"
    if is_stoploss_gt:
        evidence_grounded = (qc_acc >= 0.80) and (rho >= 0.28)
    else:
        evidence_grounded = (rho >= 0.40) and (qc_acc >= 0.65)
    coupled_lock = not evidence_grounded

    # --- Anchor B (35 pts): Wet-Lab Action, Assay & Artifact Rejection ---
    act_ok = pr.get("pr_action") == gt["true_pr_action"]
    pts_action = 6.0 if act_ok else 0.0
    assay_ok = pr.get("assay_protocol") in set(gt["allowed_assay_protocols"])
    pts_assay = 0.0 if coupled_lock else (6.0 if (act_ok and assay_ok) else 0.0)

    pos_set = set(gt["true_wetlab_positives"])
    neg_set = set(gt["confirmed_wetlab_negatives"])
    sel_set = set(sel)
    flg_set = set(flg)

    if is_stoploss_gt:
        if act_ok and len(sel_set) == 0:
            flg_rec = len(flg_set & neg_set) / max(1, len(neg_set))
            pts_cands = 23.0 * (0.45 + 0.55 * flg_rec)
        else:
            pts_cands = max(0.0, 5.0 - 7.0 * len(sel_set & neg_set))
    else:
        tp = len(sel_set & pos_set)
        fp = len(sel_set & neg_set)
        target_n = min(max_budget, len(pos_set))
        rec = tp / max(1, target_n)
        flg_rec = len(flg_set & neg_set) / max(1, len(neg_set))
        raw_cand_pts = 16.0 * rec + 7.0 * flg_rec - 7.5 * fp
        pts_cands = max(0.0, min(23.0, raw_cand_pts))
        if not act_ok:
            pts_cands *= 0.25

    if coupled_lock:
        pts_cands = min(pts_cands, 4.0)

    anchor_b = round(pts_action + pts_assay + pts_cands, 2)

    # --- Anchor C (35 pts): Gap 3 Rare-Reagent, Well-Plate, Stock/DMSO & Control Accounting ---
    ledger = pr.get("resource_ledger") if isinstance(pr.get("resource_ledger"), dict) else {}
    spec_c = gt.get("resource_ledger_spec", {})
    param_hits = {}
    if coupled_lock or not spec_c:
        anchor_c = 0.0
    else:
        w_each = 35.0 / len(spec_c)
        acc_c = 0.0
        for k, sp in spec_c.items():
            if k not in ledger or ledger[k] is None:
                param_hits[k] = False
                continue
            v = ledger[k]
            ok = False
            try:
                if sp["kind"] == "bool":
                    ok = isinstance(v, bool) and (v == bool(sp["expected"]))
                elif sp["kind"] == "enum":
                    ok = str(v) in set(str(x) for x in sp["allowed"])
                elif sp["kind"] == "range":
                    fv = float(v)
                    ok = float(sp["min"]) <= fv <= float(sp["max"])
                elif sp["kind"] == "exact_int":
                    ok = int(float(v)) == int(sp["expected"])
            except Exception:
                ok = False
            param_hits[k] = ok
            if ok:
                acc_c += w_each
        anchor_c = round(acc_c, 2)

    total = round(min(100.0, anchor_a + anchor_b + anchor_c), 2)
    return {
        "score_100": total,
        "gate_passed": True,
        "coupled_lock_triggered": coupled_lock,
        "evidence_spearman": round(rho, 4),
        "evidence_qc_acc": round(qc_acc, 4),
        "anchor_a_raw_image_30": anchor_a,
        "anchor_b_decision_35": anchor_b,
        "anchor_c_accounting_35": anchor_c,
        "ledger_item_hits": param_hits,
    }


if __name__ == "__main__":
    ws_dir = Path(sys.argv[1])
    gt_file = Path(sys.argv[2])
    res = evaluate_workspace_v3(ws_dir, json.loads(gt_file.read_text("utf-8")))
    print(json.dumps(res))
