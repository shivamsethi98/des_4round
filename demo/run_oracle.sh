#!/usr/bin/env bash
# Start ONE local DES oracle (no Cloudflare, no Redis, no Traefik) for a live demo.
# Usage: ./run_oracle.sh            (random secret key)
#        ORACLE_KEY=0123456789ABCD ./run_oracle.sh
set -euo pipefail
REPO="${DES_REPO:-$(cd "$(dirname "$0")/.." && pwd)}"
PORT="${PORT:-8000}"
export ORACLE_KEY="${ORACLE_KEY:-$(python3 -c 'import secrets;print(secrets.token_hex(7).upper())')}"
export REDIS_HOST="${REDIS_HOST:-127.0.0.1}"   # Redis is optional: the app logs an error and continues
echo "Secret 56-bit oracle key (the attacker does NOT see this): $ORACLE_KEY"
echo "Oracle on http://127.0.0.1:$PORT  (web form at /, JSON API at /api/encrypt)"
cd "$REPO"
exec python3 -m uvicorn oracle_app.main:app --host 127.0.0.1 --port "$PORT"
