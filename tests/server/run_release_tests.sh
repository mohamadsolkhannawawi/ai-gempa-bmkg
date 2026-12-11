#!/usr/bin/env sh
# Release test run for the release documents (functional, security and performance tests).
# Run it on the server, from the repo root, as the user who owns the Seisra stack:
#
#   sh tests/server/run_release_tests.sh                 # info unit http e2e (about 30-60 min)
#   sh tests/server/run_release_tests.sh restore perf    # backup restore test + k6 load test
#   sh tests/server/run_release_tests.sh info http       # any subset, in the order given
#
# Steps: info unit http e2e restore perf sso. `sso` starts and removes its own isolated stack
# (tests/server/sso/compose.sso.yaml); it does not touch the running seisra containers. Every step runs even if an earlier one fails.
# Results go to tests/results/<UTC time>/ (tracked by git, so they can be committed):
#   steps.txt           step, exit code, seconds
#   <step>.txt          full output of the step
#   junit-*.xml         pytest results
#   perf/               k6 summary exports (perf step)
#   summary.md          PASS/FAIL per check and the totals, read this first
# Values of secrets in .env (passwords, keys, tokens) and any Bearer/JWT token are replaced
# by [DISENSOR] in every file before the run ends. Nothing in the seisra stack is restarted or rebuilt here.
set -u
[ -f .env ] || { echo ".env missing: run this from the Seisra repo root on the server"; exit 1; }
[ -f compose.yaml ] || { echo "compose.yaml missing: run this from the repo root"; exit 1; }
STEPS=${*:-info unit http e2e}
ROOT=$(pwd)
OUT="tests/results/$(date -u +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"
env_value() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
WEB_PORT=$(env_value WEB_PORT)
BASE="http://localhost:${WEB_PORT:-8080}"
# slow PyPI mirror on the campus network: longer timeout and retries for pip in test containers
PIP_ENV="-e PIP_DEFAULT_TIMEOUT=120 -e PIP_RETRIES=10 -e PIP_DISABLE_PIP_VERSION_CHECK=1"

step() {
  name=$1; shift
  echo "== $name ($(date -u +%H:%M:%SZ)) -> $OUT/$name.txt"
  started=$(date +%s)
  "$@" > "$OUT/$name.txt" 2>&1
  code=$?
  echo "$name $code $(( $(date +%s) - started ))" >> "$OUT/steps.txt"
  tail -n 3 "$OUT/$name.txt" | sed 's/^/   /'
  [ "$code" = 0 ] && echo "   OK" || echo "   exit $code (see $OUT/$name.txt)"
}

# Wait (up to 5 min) until the api container reports healthy, so a test started right after a
# rebuild does not hit "connection refused".
wait_api() {
  i=0
  while [ $i -lt 60 ]; do
    state=$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q api)" 2>/dev/null)
    [ "$state" = "healthy" ] && return 0
    [ $i = 0 ] && echo "waiting for api to become healthy (now: ${state:-not running}) ..."
    i=$((i + 1)); sleep 5
  done
  echo "api is not healthy after 5 minutes: docker compose logs --tail 50 api"
  return 1
}

info() {
  echo "commit: $(git rev-parse HEAD) ($(git log -1 --format=%cd --date=iso))"
  echo "branch: $(git rev-parse --abbrev-ref HEAD)"
  echo "local changes: $(git status --porcelain | grep -v '^?? tests/results/' | wc -l) file(s)"
  echo "time (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "CPU cores: $(nproc)"; free -h | sed -n 2p | sed 's/^/memory: /'
  df -h . | tail -1 | sed 's/^/disk: /'
  docker --version; docker compose version
  echo "web: $BASE"
  echo; echo "services:"
  docker compose ps --format '{{.Service}}	{{.Status}}	{{.Image}}' | sort
  echo; echo "images built at:"
  docker compose images --format '{{.Service}} {{.Repository}}:{{.Tag}} {{.ID}}' 2>/dev/null | sort || true
}

unit() {
  fails=0
  echo "## API unit tests (Python 3.10, mongomock)"
  # The api image already holds requirement.txt (obspy, pandas, ...); only the test tools are
  # downloaded, so a slow PyPI mirror does not stop the step.
  docker run --rm $PIP_ENV -v "$ROOT":/src -w /src/services/api --entrypoint sh seisra-api -c \
    "pip install -q pytest mongomock httpx 'setuptools<70' && python -m pytest -q -p no:cacheprovider --junitxml=/src/$OUT/junit-api.xml" || fails=$((fails + 1))
  echo; echo "## AI worker unit tests (Kafka/Redis/Mongo/TensorFlow faked)"
  docker run --rm $PIP_ENV -v "$ROOT":/src -w /src/ai python:3.10-slim sh -c \
    "pip install -q -r requirements-test.txt && python -m pytest -q -p no:cacheprovider --junitxml=/src/$OUT/junit-ai.xml" || fails=$((fails + 1))
  echo; echo "## Runner unit tests (Workbench)"
  docker run --rm $PIP_ENV -v "$ROOT":/src -w /src python:3.10-slim sh -c \
    "pip install -q -r services/runner/requirements.txt mongomock pytest && python -m pytest -q -p no:cacheprovider --junitxml=/src/$OUT/junit-runner.xml services/runner/tests" || fails=$((fails + 1))
  if [ -d services/public-api/tests ]; then
    echo; echo "## Public API unit tests"
    docker run --rm $PIP_ENV -v "$ROOT":/src -w /src/services/public-api python:3.10-slim sh -c \
      "pip install -q -r requirement.txt mongomock pytest && python -m pytest -q -p no:cacheprovider --junitxml=/src/$OUT/junit-public-api.xml" || fails=$((fails + 1))
  fi
  echo; echo "## Web type check and production build"
  docker run --rm -v "$ROOT":/src -w /src/web node:20-slim sh -c \
    "npm ci --no-audit --no-fund && npm run typecheck && npm run build && ! grep -rl 'preview-admin' dist" \
    && echo "PASS web typecheck and build (no preview code in dist)" \
    || { echo "FAIL web typecheck and build"; fails=$((fails + 1)); }
  # The container ran as root: give the result files back to this user.
  docker run --rm -v "$ROOT/$OUT":/out alpine chown -R "$(id -u):$(id -g)" /out >/dev/null 2>&1 || true
  echo; echo "$fails unit group(s) failed"
  [ "$fails" = 0 ]
}

http() { sh tests/server/http_checks.sh "$BASE"; }

e2e() {
  docker compose cp tests/server/e2e_check.py api:/app/e2e_check.py
  docker compose cp samples/palu-2018-mseed.zip api:/app/e2e_sample.zip
  since=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  docker compose exec -T api python3 -u /app/e2e_check.py  # -u: keep partial output if cut off
  code=$?
  # worker logs of this run window, for the evaluation of any FAIL
  mkdir -p "$OUT/worker-logs"
  for svc in p-pick p-pick-consumer phase-arrival association locmag runner seedlink; do
    docker compose logs --no-color --since "$since" "$svc" 2>&1 | tail -n 4000 > "$OUT/worker-logs/$svc.txt"
  done
  return $code
}

restore() {
  echo "## Backup now (scripts/backup.sh, profile backup)"
  docker compose --profile backup run --rm backup sh /scripts/backup.sh || echo "FAIL backup dump"
  echo; echo "## Restore test (scripts/restore_test.sh)"
  if docker compose --profile backup run --rm backup sh /scripts/restore_test.sh; then
    echo "PASS SEC-8b restore test: every collection restored"
  else
    echo "FAIL SEC-8b restore test"; return 1
  fi
}

sso() { OUT="$OUT" sh tests/server/sso/run_sso.sh; }

perf() {
  since=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  PERF_OUT="$OUT/perf" sh tests/perf/run_perf.sh
  code=$?
  mkdir -p "$OUT/worker-logs"
  for svc in api ws-general nginx; do
    docker compose logs --no-color --since "$since" "$svc" 2>&1 | grep -v ' 200 \| 101 ' | tail -n 3000 > "$OUT/worker-logs/perf-$svc.txt"
  done
  return $code
}

for s in $STEPS; do
  case "$s" in
    info|unit|restore) step "$s" "$s" ;;
    http|e2e|perf|sso) wait_api && step "$s" "$s" ;;
    *) echo "unknown step: $s (use info unit http e2e restore perf sso)" ;;
  esac
done

if command -v python3 >/dev/null 2>&1; then
  python3 tests/server/finish_results.py "$OUT" .env
else
  docker run --rm $PIP_ENV -v "$ROOT":/src -w /src python:3.10-slim python tests/server/finish_results.py "$OUT" .env
fi
echo
echo "Done. Read $OUT/summary.md, then commit the results:"
echo "  git add $OUT && git commit -m \"test: release run $(basename "$OUT")\" && git push"
