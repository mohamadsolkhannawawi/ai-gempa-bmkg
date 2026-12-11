#!/usr/bin/env sh
# SSO test (FT-AUTH-04, FT-ORG-05) on an isolated stack: test Keycloak + Mailpit + the built
# seisra-api image in oidc mode on its own database. The main `seisra` stack keeps running with
# local login; nothing in it is restarted. Everything started here is removed at the end, and the
# test database seisra-sso-test is dropped.
# Called by tests/server/run_release_tests.sh (step `sso`), or alone from the repo root:
#   OUT=tests/results/manual sh tests/server/sso/run_sso.sh
set -u
DIR=tests/server/sso
OUT=${OUT:-tests/results/sso-$(date -u +%Y%m%d-%H%M%S)}
mkdir -p "$OUT/worker-logs"
SECRETS=$(mktemp)
chmod 600 "$SECRETS"
rand() { head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
# throwaway secrets for this run only (meet the realm password policy: 8+ chars with a digit)
{
  echo "SSO_BOOTSTRAP_PASSWORD=Kb1$(rand)"
  echo "SSO_TEST_PASSWORD=Kt1$(rand)"
  echo "SSO_ADMIN_CLIENT_SECRET=Ks1$(rand)"
  echo "SSO_DEMO_PASSWORD=Kd1$(rand)"
} > "$SECRETS"
DC="docker compose -p seisra-sso -f $DIR/compose.sso.yaml --env-file $SECRETS"
if [ -n "$(docker ps -aq --filter label=com.docker.compose.project=seisra-sso)" ]; then
  echo "another SSO test is still running (project seisra-sso); wait for it to finish"
  rm -f "$SECRETS"; exit 1
fi

cleanup() {
  for c in $(docker ps -aq --filter label=com.docker.compose.project=seisra-sso); do
    docker inspect -f '{{.Name}} status={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} error={{.State.Error}}' "$c"
  done
  for svc in kc-sso api-sso mail-sso; do
    $DC logs --no-color "$svc" 2>&1 | tail -n 3000 > "$OUT/worker-logs/sso-$svc.txt"
  done
  $DC exec -T api-sso python3 -c "import pymongo; pymongo.MongoClient('mongodb', 27017).drop_database('seisra-sso-test')" \
    && echo "test database seisra-sso-test dropped"
  $DC down -v --remove-orphans >/dev/null 2>&1 && echo "SSO test stack removed"
  rm -f "$SECRETS"
}
trap cleanup EXIT

echo "starting the SSO test stack (project seisra-sso) ..."
$DC up -d || exit 1
# the api entrypoint seeds the test database first; wait until it answers
i=0
until $DC exec -T api-sso python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8003/')" >/dev/null 2>&1; do
  i=$((i + 1))
  if [ $i -gt 60 ]; then echo "api-sso did not start within 5 minutes"; exit 1; fi
  sleep 5
done
$DC cp "$DIR/sso_check.py" api-sso:/app/sso_check.py || exit 1
$DC exec -T api-sso python3 -u /app/sso_check.py
