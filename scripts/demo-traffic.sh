#!/usr/bin/env bash
set -euo pipefail

TARGET_URL="${TARGET_URL:-http://127.0.0.1:8080}"
ROUNDS="${ROUNDS:-30}"
SLEEP_SECONDS="${SLEEP_SECONDS:-0.3}"

echo "==> Generating synthetic demo traffic against ${TARGET_URL} (${ROUNDS} rounds)..."
for i in $(seq 1 "${ROUNDS}"); do
  curl -sf "${TARGET_URL}/api/v1/info" >/dev/null
  curl -sf "${TARGET_URL}/healthz" >/dev/null
  curl -sf "${TARGET_URL}/readyz" >/dev/null
  curl -sf -H "Accept: text/html" "${TARGET_URL}/" >/dev/null
  if (( i % 10 == 0 )); then
    # Trigger occasional 404 to populate non-200 status series in Prometheus
    curl -s "${TARGET_URL}/demo-missing-route" >/dev/null || true
    echo "    Completed ${i}/${ROUNDS} rounds..."
  fi
  sleep "${SLEEP_SECONDS}"
done

echo "==> Sample /metrics output:"
curl -sf "${TARGET_URL}/metrics"
