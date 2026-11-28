#!/usr/bin/env bash
# One live-mode smoke test with real keys, on any machine that has them (e.g. your laptop).
# Starts the live page behind basic auth on localhost, runs live/smoke.py --live against it, then stops it.
#
#   export ANTHROPIC_API_KEY=...   HILMA_API_KEY=...      # real keys
#   bash live/run_live_smoke.sh
#
# Exit code 0 = replay and live run both passed.
set -euo pipefail
cd "$(dirname "$0")/.."

# Cloud sessions hide ANTHROPIC_API_KEY from commands, so the key may be stored as ANTH_API_KEY instead.
export ANTHROPIC_API_KEY="${ANTHROPIC_API_KEY:-${ANTH_API_KEY:-}}"
: "${ANTHROPIC_API_KEY:?set ANTHROPIC_API_KEY (or ANTH_API_KEY) first}"
: "${HILMA_API_KEY:?set HILMA_API_KEY first}"
unset ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN   # another tool's proxy URL or token would override the key

PORT="${PORT:-8765}"
export LIVE_USER="${LIVE_USER:-judge}"
export LIVE_PASSWORD="${LIVE_PASSWORD:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')}"

if [ ! -d .venv-live ]; then python3 -m venv .venv-live; fi
. .venv-live/bin/activate
pip install -q -r live/requirements.txt

uvicorn app:app --app-dir live --host 127.0.0.1 --port "$PORT" > /tmp/live_smoke_server.log 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
for _ in $(seq 1 40); do curl -fsS "http://127.0.0.1:$PORT/healthz" >/dev/null 2>&1 && break; sleep 0.5; done

python live/smoke.py --url "http://127.0.0.1:$PORT" --user "$LIVE_USER" --password "$LIVE_PASSWORD" --live
echo "Live smoke test passed. Server log: /tmp/live_smoke_server.log"
