#!/usr/bin/env bash
set -euo pipefail
WS_DIR="${1:-${BIOBENCH_WS_DIR:-/workspace}}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT_JSON="$(python3 "$SCRIPT_DIR/verify_pr_v3.py" "$WS_DIR" "$SCRIPT_DIR/ground_truth_pr.json")"
LOG_DIR="${HARBOR_VERIFIER_LOG_DIR:-/logs/verifier}"
if mkdir -p "$LOG_DIR" 2>/dev/null && [ -w "$LOG_DIR" ]; then
  printf '%s
' "$OUT_JSON" > "$LOG_DIR/reward.json"
  python3 -c 'import json,sys; d=json.loads(sys.argv[1]); r=d.get("reward", d.get("score_100", d.get("total_score", 0.0))/100.0); print(r)' "$OUT_JSON" > "$LOG_DIR/reward.txt"
fi
printf '%s
' "$OUT_JSON"
