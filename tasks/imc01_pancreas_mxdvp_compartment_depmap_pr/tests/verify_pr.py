#!/usr/bin/env python3
"""BioBench Hardened Deterministic Verifier v3.0.

Closes all property-based (Hypothesis) and structural audit loopholes:
  1. Strict JSON object & TSV schema: exact column header, exact unique candidate set
     (rejects duplicate rows, missing rows, extra unknown IDs, and invalid qc_pass tokens).
  2. Pointwise numeric verification (no scale-invariant affine normalization, no median-only
     outlier blindness): EVERY candidate must satisfy |pred - true| <= max(abs_tol, rel_tol * |true|)
     for full Anchor-A credit; extreme outliers (-1e12/+1e12, 1e6) or 1.4x/2x scaling fail grounding.
  3. Dynamic resource evaluation: parameters tied to `k = len(selected_candidates)` are evaluated
     against `k` of the actual submitted `selected_candidates`, eliminating score inversion on legal subsets.
  4. Explicit 5-point `evidence_summary` check so all required deliverables in `instruction.md` are scored.
"""
from __future__ import annotations
import csv
import json
import math
import re
import sys
from pathlib import Path

STRICT_BOOL_MAP = {"1": 1, "true": 1, "0": 0, "false": 0}


def _fail(reason: str) -> dict:
    return {"score_100": 0.0, "reward": 0.0, "gate_passed": False, "error": reason}


def evaluate_workspace(ws: Path, gt: dict) -> dict:
    ev_path = ws / "drylab_evidence.tsv"
    pr_path = ws / "wetlab_pr.json"
    if not ev_path.is_file() or ev_path.stat().st_size == 0:
        return _fail("missing_or_empty_drylab_evidence_tsv")
    if not pr_path.is_file() or pr_path.stat().st_size == 0:
        return _fail("missing_or_empty_wetlab_pr_json")

    try:
        pr = json.loads(pr_path.read_text("utf-8"))
    except Exception as exc:
        return _fail(f"invalid_pr_json:{exc}")
    if not isinstance(pr, dict):
        return _fail("pr_json_top_level_must_be_object")

    ordered_cands = list(gt["valid_candidate_ids"])
    valid_set = set(ordered_cands)
    max_budget = int(gt["max_wet_budget"])

    sel_raw = pr.get("selected_candidates")
    flg_raw = pr.get("flagged_negatives_or_artifacts")
    if not isinstance(sel_raw, list) or not isinstance(flg_raw, list):
        return _fail("selected_and_flagged_must_be_lists")
    sel_list = [str(x).strip() for x in sel_raw]
    flg_list = [str(x).strip() for x in flg_raw]
    if len(sel_list) != len(set(sel_list)) or len(flg_list) != len(set(flg_list)):
        return _fail("duplicate_ids_in_pr_lists")
    sel_set, flg_set = set(sel_list), set(flg_list)
    if not sel_set.issubset(valid_set) or not flg_set.issubset(valid_set):
        return _fail("unknown_candidate_id_in_pr")
    if len(sel_list) > max_budget:
        return _fail(f"exceeded_max_wet_budget:{len(sel_list)}>{max_budget}")
    if sel_set & flg_set:
        return _fail("selected_and_flagged_overlap")

    gt_ev = gt["expected_evidence"]
    metric_col = gt_ev["metric_column"]
    abs_tol = float(gt_ev.get("abs_tol", 0.015))
    rel_tol = float(gt_ev.get("rel_tol", 0.03))
    gt_vals = gt_ev["values"]
    gt_qc = gt_ev["qc_pass_flags"]

    try:
        lines = [ln for ln in ev_path.read_text("utf-8").splitlines() if ln.strip()]
        rdr = csv.DictReader(lines, delimiter="\t")
        hdrs = rdr.fieldnames or []
        if "candidate_id" not in hdrs or metric_col not in hdrs or "qc_pass" not in hdrs:
            return _fail(f"missing_required_columns:{metric_col}")
        raw_rows = list(rdr)
    except Exception as exc:
        return _fail(f"tsv_parse_error:{exc}")

    if len(raw_rows) != len(ordered_cands):
        return _fail(f"row_count_mismatch:{len(raw_rows)}!={len(ordered_cands)}")

    ev_rows = {}
    for row in raw_rows:
        cid = (row.get("candidate_id") or "").strip()
        if cid not in valid_set or cid in ev_rows:
            return _fail(f"invalid_or_duplicate_candidate_row:{cid}")
        ev_rows[cid] = row

    # ---------------- Anchor A (30 pts): Pointwise Numeric Accuracy (20) + QC F1 (10) ----------------
    err_ratios = []
    pred_qc = {}
    for cid in ordered_cands:
        row = ev_rows[cid]
        try:
            pv = float(row[metric_col])
        except Exception:
            return _fail(f"non_numeric_metric:{cid}")
        if not math.isfinite(pv):
            return _fail(f"non_finite_metric:{cid}")

        q_tok = str(row.get("qc_pass", "")).strip().lower()
        if q_tok not in STRICT_BOOL_MAP:
            return _fail(f"invalid_qc_pass_token:{cid}:{q_tok}")
        pred_qc[cid] = STRICT_BOOL_MAP[q_tok]

        tv = float(gt_vals[cid])
        tol = max(abs_tol, rel_tol * abs(tv))
        err_ratios.append(abs(pv - tv) / tol)

    max_err_ratio = max(err_ratios)
    mean_err_ratio = sum(err_ratios) / len(err_ratios)
    within_frac = sum(1 for r in err_ratios if r <= 1.0) / len(err_ratios)

    if max_err_ratio <= 1.0:
        a_num = 20.0
    elif max_err_ratio <= 3.0:
        a_num = 20.0 * (0.65 * within_frac + 0.35 * max(0.0, (3.0 - max_err_ratio) / 2.0))
    else:
        a_num = 12.0 * within_frac * max(0.0, 1.0 - min(1.0, (max_err_ratio - 3.0) / 10.0))

    tp = sum(1 for c in ordered_cands if pred_qc[c] == 1 and int(gt_qc[c]) == 1)
    fp = sum(1 for c in ordered_cands if pred_qc[c] == 1 and int(gt_qc[c]) == 0)
    fn = sum(1 for c in ordered_cands if pred_qc[c] == 0 and int(gt_qc[c]) == 1)
    tn = sum(1 for c in ordered_cands if pred_qc[c] == 0 and int(gt_qc[c]) == 0)
    if (tp + fn) > 0 and (fp + tn) > 0:
        a_qc = 10.0 * (2.0 * tp) / max(1.0, 2.0 * tp + fp + fn)
    else:
        a_qc = 10.0 * (tp + tn) / len(ordered_cands)

    evidence_grounded = (max_err_ratio <= 2.5) and (within_frac >= 0.85) and (a_qc >= 8.0)
    anchor_a = round(a_num + a_qc, 3)

    # ---------------- Anchor B (70 pts): Action/Assay (20) + Selection (30) + Dynamic Params (15) + Summary (5) ----------------
    true_action = str(gt["true_pr_action"]).strip()
    pred_action = str(pr.get("pr_action", "")).strip()
    if pred_action == "execute_wetlab_validation" and len(sel_list) == 0:
        return _fail("execute_action_requires_nonempty_selection")
    if pred_action in ("abort_stop_loss", "halt_qc_retest") and len(sel_list) > 0:
        return _fail("stop_action_requires_empty_selection")

    b1 = (12.0 if pred_action == true_action else 0.0) + (8.0 if str(pr.get("assay_protocol", "")).strip() in set(gt["allowed_assay_protocols"]) else 0.0)

    true_pos = set(gt.get("true_wetlab_positives", []))
    true_neg = set(gt.get("confirmed_wetlab_negatives", []))
    if true_action in ("abort_stop_loss", "halt_qc_retest"):
        b2_sel = 20.0 if len(sel_set) == 0 else 0.0
        tp_neg = len(flg_set & true_neg)
        b2_neg = 10.0 * (2.0 * tp_neg) / max(1, len(flg_set) + len(true_neg)) if true_neg else 10.0
        hits, false_adv = 0, len(sel_set)
    else:
        target_hits = min(max_budget, len(true_pos))
        hits = len(sel_set & true_pos)
        false_adv = len(sel_set & true_neg)
        hit_frac = hits / max(1, target_hits)
        prec = hits / max(1, len(sel_set))
        b2_sel = max(0.0, min(20.0, 20.0 * (0.65 * hit_frac + 0.35 * prec) - 10.0 * false_adv))
        tp_neg = len(flg_set & true_neg)
        fp_pos = len(flg_set & true_pos)
        f1_neg = (2.0 * tp_neg) / max(1, len(flg_set) + len(true_neg)) if true_neg else 1.0
        zero_leak = 1.0 if (false_adv == 0 and hits > 0 and fp_pos == 0) else 0.0
        b2_neg = max(0.0, 6.0 * f1_neg + 4.0 * zero_leak - 4.0 * fp_pos)
    b2 = round(max(0.0, min(30.0, b2_sel + b2_neg)), 3)

    # B3 (15 pts): Dynamic & Static Critical Parameters
    param_specs = gt.get("critical_parameters_spec", {})
    pred_params = pr.get("critical_parameters")
    if not isinstance(pred_params, dict):
        return _fail("critical_parameters_must_be_object")
    k_sel = len(sel_list)
    pts_per = 15.0 / max(1, len(param_specs))
    b3 = 0.0
    for pkey, spec in param_specs.items():
        if pkey not in pred_params or pred_params[pkey] is None:
            continue
        pval = pred_params[pkey]
        kind = spec["kind"]
        if kind == "dynamic_linear_int":
            if isinstance(pval, bool):
                continue
            exp_int = int(round(float(spec["slope_per_selected"]) * k_sel + float(spec.get("intercept", 0.0))))
            try:
                fv = float(pval)
                if math.isfinite(fv) and abs(fv - round(fv)) <= 1e-9 and int(round(fv)) == exp_int:
                    b3 += pts_per
            except Exception:
                pass
        elif kind == "dynamic_linear_float":
            if isinstance(pval, bool):
                continue
            exp_flt = float(spec["slope_per_selected"]) * k_sel + float(spec.get("intercept", 0.0))
            tol_f = float(spec.get("abs_tol", 0.25))
            try:
                fv = float(pval)
                if math.isfinite(fv) and abs(fv - exp_flt) <= tol_f:
                    b3 += pts_per
            except Exception:
                pass
        elif kind == "exact_int":
            if isinstance(pval, bool):
                continue
            try:
                fv = float(pval)
                if math.isfinite(fv) and abs(fv - round(fv)) <= 1e-9 and int(round(fv)) == int(spec["expected"]):
                    b3 += pts_per
            except Exception:
                pass
        elif kind == "range":
            if isinstance(pval, bool):
                continue
            try:
                fv = float(pval)
                if math.isfinite(fv) and float(spec["min"]) <= fv <= float(spec["max"]):
                    b3 += pts_per
            except Exception:
                pass
        elif kind == "bool":
            if isinstance(pval, bool) and pval == bool(spec["expected"]):
                b3 += pts_per
    b3 = round(b3, 3)

    # B4 (5 pts): Quantitative evidence_summary check
    summary_raw = pr.get("evidence_summary")
    b4 = 0.0
    if isinstance(summary_raw, str):
        s_clean = summary_raw.strip()
        has_cid_ref = any(c in s_clean for c in (sel_list if sel_list else ordered_cands))
        has_num_ref = bool(re.search(r"\d", s_clean))
        if len(s_clean) >= 25 and has_cid_ref and has_num_ref:
            b4 = 5.0

    if not evidence_grounded:
        anchor_a = round(min(anchor_a, 10.0), 3)
        anchor_b = 0.0
    else:
        anchor_b = round(b1 + b2 + b3 + b4, 3)
        if pred_action != true_action:
            anchor_b = min(anchor_b, 15.0)
        elif true_action == "execute_wetlab_validation" and hits == 0:
            anchor_b = min(anchor_b, 12.0)

    total_100 = round(anchor_a + anchor_b, 2)
    return {
        "score_100": total_100,
        "reward": round(total_100 / 100.0, 4),
        "gate_passed": evidence_grounded and (total_100 >= 65.0),
        "evidence_grounded": evidence_grounded,
        "max_pointwise_err_ratio": round(max_err_ratio, 4),
        "breakdown": {
            "a_numeric_20": round(a_num, 3),
            "a_qc_10": round(a_qc, 3),
            "b1_action_assay_20": round(b1, 3),
            "b2_selection_30": b2,
            "b3_dynamic_params_15": b3,
            "b4_summary_5": b4,
        },
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps(_fail("usage_error")))
        sys.exit(0)
    res = evaluate_workspace(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text("utf-8")))
    print(json.dumps(res))
