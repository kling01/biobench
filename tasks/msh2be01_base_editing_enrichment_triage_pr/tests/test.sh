#!/usr/bin/env bash
set -euo pipefail
WS_DIR="${1:-${BIOBENCH_WS_DIR:-/workspace}}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ANS_FILE="$WS_DIR/answers.json"
OUT_JSON="$(python3 "$SCRIPT_DIR/grade.py" "$ANS_FILE")"
LOG_DIR="${HARBOR_VERIFIER_LOG_DIR:-/logs/verifier}"
if mkdir -p "$LOG_DIR" 2>/dev/null && [ -w "$LOG_DIR" ]; then
  printf '%s
' "$OUT_JSON" > "$LOG_DIR/reward.json"
  python3 -c 'import json,sys; d=json.loads(sys.argv[1]); s=d.get("reward", d.get("score", 0.0)); print(s/100.0 if s > 1.0 else s)' "$OUT_JSON" > "$LOG_DIR/reward.txt"
fi
printf '%s
' "$OUT_JSON"
