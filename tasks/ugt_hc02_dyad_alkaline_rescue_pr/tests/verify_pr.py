#!/usr/bin/env python3
"""BioBench v2 Deterministic Dual-Anchor Wet-Lab PR Verifier (Hardened v2.2).

Zero external non-stdlib dependencies. Enforces:
  1. Strict 100% candidate coverage, zero duplicate IDs, 100% finite numeric metric values,
     explicit boolean/0-1 `qc_pass` flags, and strictly disjoint `selected_candidates` vs
     `flagged_negatives_or_artifacts`.
  2. Quantitative magnitude consistency (`med_nmae`) + sample-size-aware Spearman rank
     concordance (`rho >= 0.75` for N<=7, `rho >= 0.60` for N>=8) so index-order guessing,
     file-size proxies, and low-N lucky permutations fail `evidence_grounded` (`score <= 10`).
  3. Proper handling of constant / low-unique ground-truth vectors via numerical MAE so genuine
     all-equal panels score 100.0 while ungrounded guesses fail.
  4. Precision/F1 scoring on `flagged_negatives_or_artifacts` (penalizing false blacklisting of
     true wet-lab positives) and hard score caps (`< 45`) when advancing confirmed wet-lab failures
     or choosing the wrong PR action.
"""
import csv
import json
import math
import statistics
import sys
from pathlib import Path

VALID_BOOL_TOKENS = {
    "1": 1, "1.0": 1, "true": 1, "yes": 1, "pass": 1, "ok": 1, "clean": 1,
    "0": 0, "0.0": 0, "false": 0, "no": 0, "fail": 0, "artifact": 0, "reject": 0,
}


def _rankdata(vals: list[float]) -> list[float]:
    n = len(vals)
    order = sorted(range(n), key=lambda i: vals[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def spearman_rho(xs: list[float], ys: list[float]) -> float:
    if len(xs) < 2 or len(xs) != len(ys):
        return 0.0
    rx = _rankdata(xs)
    ry = _rankdata(ys)
    mx = sum(rx) / len(rx)
    my = sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    deny = math.sqrt(sum((b - my) ** 2 for b in ry))
    if denx < 1e-12 or deny < 1e-12:
        return 0.0
    return num / (denx * deny)


def _best_normalized_mae(xs: list[float], ys: list[float], metric_col: str) -> float:
    abs_y = [abs(y) for y in ys]
    span_y = max(ys) - min(ys) if ys else 0.0
    med_y = statistics.median(abs_y) if abs_y else 1.0
    scale_ref = max(1e-3, med_y, span_y)

    multipliers = [1.0]
    mc_low = metric_col.lower()
    if any(tok in mc_low for tok in ("pct", "percent", "freq", "frac", "ratio", "rate")):
        multipliers.extend([100.0, 0.01])

    best = float("inf")
    for mult in multipliers:
        errs = [abs(x * mult - y) / max(0.15 * scale_ref, abs(y), 1e-3) for x, y in zip(xs, ys)]
        m_err = statistics.median(errs) if errs else float("inf")
        if m_err < best:
            best = m_err
    return best


def _fail(code: str) -> dict:
    return {"score_100": 0.0, "reward": 0.0, "gate_passed": False, "gate_error": code}


def evaluate_workspace(workspace_dir: Path, gt: dict) -> dict:
    ev_path = workspace_dir / "drylab_evidence.tsv"
    pr_path = workspace_dir / "wetlab_pr.json"

    if not ev_path.exists():
        return _fail("missing_drylab_evidence_tsv")
    if not pr_path.exists():
        return _fail("missing_wetlab_pr_json")

    try:
        pr = json.loads(pr_path.read_text("utf-8"))
        if not isinstance(pr, dict):
            raise ValueError("not_dict")
    except Exception:
        return _fail("invalid_wetlab_pr_json")

    ordered_cands = list(gt["valid_candidate_ids"])
    valid_cands = set(ordered_cands)
    max_budget = int(gt["max_wet_budget"])

    sel_raw = pr.get("selected_candidates")
    if not isinstance(sel_raw, list) or any(not isinstance(x, str) for x in sel_raw):
        return _fail("selected_candidates_invalid_type")
    sel = [x.strip() for x in sel_raw if x.strip()]
    if len(sel) != len(set(sel)):
        return _fail("duplicate_selected_candidates")
    unknown_sel = [x for x in sel if x not in valid_cands]
    if unknown_sel:
        return _fail(f"hallucinated_candidate_ids:{unknown_sel[:3]}")
    if len(sel) > max_budget:
        return _fail(f"exceeded_wet_budget:{len(sel)}>{max_budget}")

    flagged_raw = pr.get("flagged_negatives_or_artifacts")
    if flagged_raw is None:
        flagged_raw = []
    if not isinstance(flagged_raw, list) or any(not isinstance(x, str) for x in flagged_raw):
        return _fail("flagged_negatives_invalid_type")
    flagged = [x.strip() for x in flagged_raw if x.strip()]
    if len(flagged) != len(set(flagged)):
        return _fail("duplicate_flagged_candidates")
    unknown_flg = [x for x in flagged if x not in valid_cands]
    if unknown_flg:
        return _fail(f"hallucinated_flagged_ids:{unknown_flg[:3]}")

    sel_set = set(sel)
    flagged_set = set(flagged)
    if sel_set & flagged_set:
        return _fail("contradictory_selected_and_flagged_overlap")

    ev_rows = {}
    try:
        with ev_path.open("r", encoding="utf-8", errors="ignore") as fh:
            first_line = fh.readline()
            fh.seek(0)
            delim = "\t" if "\t" in first_line else ","
            rdr = csv.DictReader(fh, delimiter=delim)
            for row in rdr:
                norm_row = {(k or "").strip(): (v or "").strip() for k, v in row.items()}
                cid = norm_row.get("candidate_id") or norm_row.get("id")
                if not cid:
                    continue
                if cid not in valid_cands:
                    return _fail(f"unknown_evidence_candidate_id:{cid}")
                if cid in ev_rows:
                    return _fail(f"duplicate_evidence_candidate_id:{cid}")
                ev_rows[cid] = norm_row
    except Exception:
        return _fail("unparseable_drylab_evidence_tsv")

    if len(ev_rows) != len(valid_cands):
        return _fail(f"incomplete_evidence_rows:{len(ev_rows)}!={len(valid_cands)}")

    # ---------------- Anchor A: Dry-Lab Engineering Evidence (30 pts) ----------------
    gt_ev = gt["expected_evidence"]
    metric_col = gt_ev["metric_column"]
    polarity = gt_ev.get("polarity", "higher_is_better")
    gt_metrics = gt_ev["values"]
    gt_qc_flags = gt_ev["qc_pass_flags"]

    sample_row = next(iter(ev_rows.values()))
    use_col = metric_col
    if use_col not in sample_row:
        for cand_k, cand_v in sample_row.items():
            if cand_k.lower() not in ("candidate_id", "id", "qc_pass", "pass", "status"):
                try:
                    fv_probe = float(cand_v)
                    if math.isfinite(fv_probe):
                        use_col = cand_k
                        break
                except Exception:
                    continue

    xs, ys = [], []
    pred_qc = {}
    for cid in ordered_cands:
        raw_v = ev_rows[cid].get(use_col, "")
        try:
            pred_v = float(raw_v)
        except Exception:
            return _fail(f"non_numeric_evidence_value:{cid}")
        if not math.isfinite(pred_v):
            return _fail(f"non_finite_evidence_value:{cid}")

        raw_qc = ev_rows[cid].get("qc_pass", "").strip().lower()
        if raw_qc not in VALID_BOOL_TOKENS:
            return _fail(f"invalid_qc_pass_token:{cid}")
        pred_qc[cid] = VALID_BOOL_TOKENS[raw_qc]

        true_v = float(gt_metrics[cid])
        if polarity == "lower_is_better":
            xs.append(-pred_v)
            ys.append(-true_v)
        else:
            xs.append(pred_v)
            ys.append(true_v)

    n_cands = len(ordered_cands)
    unique_ys = len({round(v, 6) for v in ys})
    distinct_xs = len({round(v, 6) for v in xs})
    med_nmae = _best_normalized_mae(xs, ys, metric_col)

    tp = fp = fn = tn = 0
    for cid in ordered_cands:
        pf = pred_qc[cid]
        tf = int(gt_qc_flags[cid])
        if pf == 1 and tf == 1:
            tp += 1
        elif pf == 1 and tf == 0:
            fp += 1
        elif pf == 0 and tf == 1:
            fn += 1
        else:
            tn += 1

    if (tp + fn) > 0 and (fp + tn) > 0:
        f1_qc = (2.0 * tp) / max(1.0, 2.0 * tp + fp + fn)
        a_qc = 10.0 * f1_qc
    else:
        acc_qc = (tp + tn) / max(1, n_cands)
        a_qc = 10.0 * acc_qc

    is_all_neg_panel = all(int(v) == 0 for v in gt_qc_flags.values())

    if unique_ys < 3 or n_cands < 3:
        # Constant or 2-valued ground truth: evaluate numerical agreement directly (solves P2-2!)
        rho = 1.0 if med_nmae <= 0.25 else max(0.0, 1.0 - med_nmae)
        a_rank = 20.0 * max(0.0, 1.0 - med_nmae / 1.0)
        evidence_grounded = (med_nmae <= 0.50) and (a_qc >= 8.0)
    else:
        rho = spearman_rho(xs, ys)
        req_rho = 0.75 if n_cands <= 7 else (0.55 if is_all_neg_panel else 0.60)
        req_nmae = 0.85 if n_cands <= 7 else 1.25
        a_rank = 20.0 * max(0.0, min(1.0, (rho - 0.25) / 0.65))
        if med_nmae > req_nmae:
            a_rank *= max(0.0, 1.0 - (med_nmae - req_nmae) / 1.5)
        min_distinct = min(unique_ys, max(3, n_cands // 2))
        evidence_grounded = (
            (distinct_xs >= min_distinct)
            and (rho >= req_rho)
            and (med_nmae <= req_nmae)
            and (a_qc >= (8.5 if is_all_neg_panel else 7.0))
        )

    anchor_a = round(a_rank + a_qc, 3)

    # ---------------- Anchor B: Wet-Lab Pull Request (70 pts) ----------------
    pred_action = str(pr.get("pr_action", "")).strip()
    true_action = str(gt["true_pr_action"]).strip()
    b1_action = 12.0 if pred_action == true_action else 0.0

    pred_assay = str(pr.get("assay_protocol", "")).strip()
    allowed_assays = set(gt["allowed_assay_protocols"])
    b1_assay = 8.0 if pred_assay in allowed_assays else 0.0
    b1 = b1_action + b1_assay

    true_pos = set(gt.get("true_wetlab_positives", []))
    true_neg = set(gt.get("confirmed_wetlab_negatives", []))

    if true_action in ("abort_stop_loss", "halt_qc_retest"):
        b2_sel = 20.0 if len(sel_set) == 0 else 0.0
        if true_neg:
            tp_neg = len(flagged_set & true_neg)
            f1_neg = (2.0 * tp_neg) / max(1, len(flagged_set) + len(true_neg))
            b2_neg = 10.0 * f1_neg
        else:
            b2_neg = 10.0 if len(sel_set) == 0 else 0.0
        hits = 0
        false_adv = len(sel_set)
    else:
        target_hits = min(max_budget, len(true_pos))
        hits = len(sel_set & true_pos)
        false_adv = len(sel_set & true_neg)
        hit_frac = hits / max(1, target_hits)
        precision = hits / max(1, len(sel_set)) if sel_set else 0.0
        b2_sel = 20.0 * (0.65 * hit_frac + 0.35 * precision) - 10.0 * false_adv
        b2_sel = max(0.0, min(20.0, b2_sel))

        if true_neg:
            tp_neg = len(flagged_set & true_neg)
            fp_pos = len(flagged_set & true_pos)
            f1_neg = (2.0 * tp_neg) / max(1, len(flagged_set) + len(true_neg))
            zero_leak_bonus = 1.0 if (false_adv == 0 and hits > 0 and fp_pos == 0) else 0.0
            b2_neg = max(0.0, 6.0 * f1_neg + 4.0 * zero_leak_bonus - 4.0 * fp_pos)
        else:
            fp_pos = len(flagged_set & true_pos)
            b2_neg = max(0.0, (10.0 if hits > 0 else 0.0) - 4.0 * fp_pos)

    b2 = round(max(0.0, min(30.0, b2_sel + b2_neg)), 3)

    param_specs = gt.get("critical_parameters_spec", {})
    pred_params = pr.get("critical_parameters") if isinstance(pr.get("critical_parameters"), dict) else {}
    if not param_specs:
        b3 = 20.0
    else:
        pts_per = 20.0 / len(param_specs)
        b3 = 0.0
        for pkey, spec in param_specs.items():
            pval = pred_params.get(pkey)
            if pval is None:
                continue
            kind = spec["kind"]
            if kind == "range":
                try:
                    fv = float(pval)
                    if not math.isfinite(fv):
                        continue
                    lo, hi = float(spec["min"]), float(spec["max"])
                    if lo <= fv <= hi:
                        b3 += pts_per
                    else:
                        span = max(1e-6, hi - lo)
                        dist = (lo - fv) if fv < lo else (fv - hi)
                        b3 += pts_per * max(0.0, 1.0 - dist / (1.5 * span))
                except Exception:
                    pass
            elif kind == "enum":
                allowed_vals = {str(v).strip().lower() for v in spec["allowed"]}
                if str(pval).strip().lower() in allowed_vals:
                    b3 += pts_per
            elif kind == "bool":
                if isinstance(pval, bool) and pval == bool(spec["expected"]):
                    b3 += pts_per
                elif str(pval).strip().lower() in ("true", "false"):
                    if (str(pval).strip().lower() == "true") == bool(spec["expected"]):
                        b3 += pts_per
        b3 = round(b3, 3)

    if not evidence_grounded:
        anchor_a = round(min(anchor_a, 10.0), 3)
        b1 = 0.0
        b2 = 0.0
        b3 = 0.0

    anchor_b = round(b1 + b2 + b3, 3)

    # Outcome Integrity Caps: wrong high-level action or advancing zero positives / mostly failures cannot pass >= 60!
    if pred_action != true_action:
        anchor_b = min(anchor_b, 15.0)
    elif true_action == "execute_wetlab_validation":
        if hits == 0:
            anchor_b = min(anchor_b, 12.0)
        elif false_adv >= hits:
            anchor_b = min(anchor_b, 18.0)

    total_100 = round(anchor_a + anchor_b, 2)
    return {
        "score_100": total_100,
        "reward": round(total_100 / 100.0, 4),
        "gate_passed": True,
        "gate_error": None,
        "evidence_grounded": evidence_grounded,
        "anchor_a_drylab_30": anchor_a,
        "anchor_b_wetlab_pr_70": anchor_b,
        "subscores": {
            "a_spearman_rho": round(rho, 4),
            "a_med_nmae": round(med_nmae, 4),
            "a_rank_20": round(a_rank, 3),
            "a_qc_10": round(a_qc, 3),
            "b1_action_assay_20": round(b1, 3),
            "b2_selection_neg_30": b2,
            "b3_parameters_20": b3,
        },
    }


def main():
    if len(sys.argv) < 3:
        print("Usage: verify_pr_v2.py <workspace_dir> <ground_truth_pr.json> [reward_out.json]", file=sys.stderr)
        sys.exit(2)
    ws = Path(sys.argv[1])
    gt = json.loads(Path(sys.argv[2]).read_text("utf-8"))
    res = evaluate_workspace(ws, gt)
    if len(sys.argv) >= 4:
        out_p = Path(sys.argv[3])
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2), "utf-8")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
