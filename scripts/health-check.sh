#!/usr/bin/env bash
# Quick health check — exits 0 if healthy, 1 if degraded.
# Usage: BACKEND_URL=http://localhost:8000 bash scripts/health-check.sh

set -euo pipefail

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"

echo "[health] Checking $BACKEND_URL/api/health ..."
RESPONSE=$(curl -sf --max-time 10 "$BACKEND_URL/api/health" 2>/dev/null) || {
  echo "[health] FAIL — backend unreachable"
  exit 1
}

STATUS=$(echo "$RESPONSE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status','unknown'))")

if [ "$STATUS" = "ok" ]; then
  echo "[health] OK — backend is healthy"
  exit 0
else
  echo "[health] DEGRADED — status=$STATUS"
  echo "$RESPONSE" | python3 -m json.tool
  exit 1
fi
