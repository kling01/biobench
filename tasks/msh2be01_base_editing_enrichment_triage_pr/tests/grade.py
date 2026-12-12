#!/usr/bin/env python3
"""Hardened grader v3.0 — pointwise tolerance, dynamic resource accounting, strict schema."""
import json, sys, os

def load_gold():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold.json")) as f:
        return json.load(f)

def close(a, b, rel=0.02, absol=1e-9):
    if a is None or b is None: return False
    try: a, b = float(a), float(b)
    except (TypeError, ValueError): return False
    if b == 0: return abs(a - b) <= absol
    return abs(a - b) / max(abs(b), 1e-12) <= rel

def grade(ans):
    gold = load_gold()
    score = 0.0
    detail = []
    if not isinstance(ans, dict):
        return 0.0, ["answers.json top level must be an object"]

    # --- 1. spectrum_qc: 20 pts ---
    sq = ans.get("spectrum_qc")
    if isinstance(sq, dict):
        per = 20.0 / 6
        for k, gv in gold["spectrum_qc"].items():
            av = sq.get(k)
            ok = close(av, gv) if isinstance(gv, float) else (av == gv)
            if ok: score += per
            else: detail.append(f"spectrum_qc.{k}: got {av!r} want {gv!r}")
    else:
        detail.append("spectrum_qc missing/not object")

    # --- 2. candidates pointwise: 40 pts ---
    cands = ans.get("candidates")
    gc = {c["residue"]: c for c in gold["candidates"]}
    if isinstance(cands, list) and len(cands) == 12 and all(isinstance(c, dict) for c in cands):
        amap = {}
        for c in cands: amap[c.get("residue")] = c
        if sorted(amap) == sorted(gc):
            nfields = 12 * 5
            per = 40.0 / nfields
            for res, g in gc.items():
                a = amap[res]
                for fld in ("baseline", "postsel", "enrichment", "consensus_frac"):
                    if close(a.get(fld), g[fld]): score += per
                    else: detail.append(f"cand{res}.{fld}: got {a.get(fld)!r} want {g[fld]!r}")
                if a.get("is_hit") == g["is_hit"]: score += per
                else: detail.append(f"cand{res}.is_hit: got {a.get('is_hit')!r} want {g['is_hit']!r}")
        else:
            detail.append("candidates residue set mismatch")
    else:
        detail.append("candidates missing/not 12 objects")

    # --- 3. hit_count exact: 10 pts ---
    if ans.get("hit_count") == gold["hit_count"]: score += 10.0
    else: detail.append(f"hit_count: got {ans.get('hit_count')!r} want {gold['hit_count']!r}")

    # --- 4. selected_candidates exact ordered: 15 pts ---
    if ans.get("selected_candidates") == gold["selected_candidates"]: score += 15.0
    else: detail.append(f"selected_candidates: got {ans.get('selected_candidates')!r} want {gold['selected_candidates']!r}")

    # --- 5. dynamic resource accounting: 10 pts ---
    ru = ans.get("resource_usage")
    sel = ans.get("selected_candidates")
    if isinstance(ru, dict) and isinstance(sel, list) and len(sel) > 0 and all(isinstance(x, int) for x in sel):
        n = len(set(sel))
        if ru.get("plasmids") == 2 * n and ru.get("wells") == 6 * n:
            score += 10.0
        else:
            detail.append(f"resource_usage inconsistent with {n} unique selected: got {ru!r} want plasmids={2*n}, wells={6*n}")
    else:
        detail.append("resource_usage/selected_candidates malformed")

    # --- 6. evidence_summary: 5 pts ---
    es = ans.get("evidence_summary")
    if isinstance(es, str) and len(es.strip()) >= 80:
        score += 5.0
    else:
        detail.append("evidence_summary missing or < 80 chars")

    return round(score, 2), detail

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "/workspace/answers.json"
    try:
        with open(path) as f:
            ans = json.load(f)
    except Exception as e:
        print(json.dumps({"score": 0.0, "error": f"cannot parse answers.json: {e}"}))
        sys.exit(0)
    if isinstance(ans, list):
        print(json.dumps({"score": 0.0, "error": "top level must be object not array"}))
        sys.exit(0)
    score, detail = grade(ans)
    print(json.dumps({"score": score, "detail": detail[:40]}, ensure_ascii=False, indent=1))
