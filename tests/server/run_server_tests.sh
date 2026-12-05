#!/usr/bin/env sh
# Run every Seisra test on a server with Docker. From the repo root:
#   sh tests/server/run_server_tests.sh            # unit tests + full stack + end-to-end checks
#   sh tests/server/run_server_tests.sh unit       # unit tests only (no stack)
#   sh tests/server/run_server_tests.sh e2e        # end-to-end checks against a running stack
# Extra arguments after `e2e` go to e2e_check.py, e.g. --mseed /app/event.mseed --stations /app/stations.csv
# See tests/server/README.md. Results are printed; the exit code is non-zero on any failure.
set -eu
MODE=${1:-all}
[ $# -gt 0 ] && shift
ROOT=$(pwd)

unit() {
  echo "== API unit tests (Python 3.10, mongomock)"
  docker run --rm -v "$ROOT":/src -w /src/services/api python:3.10-slim sh -c \
    "pip install -q -r requirements-dev.txt && python -m pytest -q"
  echo "== AI worker unit tests (Kafka/Redis/Mongo/TensorFlow faked)"
  docker run --rm -v "$ROOT":/src -w /src/ai python:3.10-slim sh -c \
    "pip install -q -r requirements-test.txt && python -m pytest -q"
  echo "== Runner unit tests (Workbench scenario, PRD D9)"
  docker run --rm -v "$ROOT":/src -w /src python:3.10-slim sh -c \
    "pip install -q -r services/runner/requirements.txt mongomock pytest && python -m pytest -q services/runner/tests"
  echo "== Web type check and build"
  docker run --rm -v "$ROOT":/src -w /src/web node:20-slim sh -c \
    "npm ci --no-audit --no-fund && npm run typecheck && npm run build && ! grep -rl 'preview-admin' dist"
  echo "== Compose file"
  docker compose --profile all config -q
}

stack() {
  [ -f .env ] || { echo ".env missing: cp .env.example .env and fill JWT_SECRET_KEY / INITIAL_ADMIN_PASSWORD"; exit 1; }
  echo "== Starting the full stack (profile all)"
  docker compose --profile all up -d --build
  echo "== Waiting for the API"
  for i in $(seq 1 60); do
    if docker compose exec -T api python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8003/')" 2>/dev/null; then
      break
    fi
    sleep 5
  done
}

e2e() {
  echo "== End-to-end checks"
  docker compose cp tests/server/e2e_check.py api:/app/e2e_check.py
  docker compose cp samples/palu-2018-mseed.zip api:/app/e2e_sample.zip   # official sample (PRD D12)
  docker compose exec -T api python3 /app/e2e_check.py "$@"
}

case "$MODE" in
  unit) unit ;;
  e2e) e2e "$@" ;;
  all) unit; stack; e2e "$@" ;;
  *) echo "usage: $0 [all|unit|e2e] [e2e options]"; exit 2 ;;
esac
