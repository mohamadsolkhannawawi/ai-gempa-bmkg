#!/usr/bin/env sh
# Performance tests for the release document (PTD). From the repo root on the server:
#   sh tests/perf/run_perf.sh
# Uses the grafana/k6 image (nothing to install), the admin account from .env (passed to the
# container as environment, never as arguments), and writes tests/perf/results/<time>/.
set -eu
[ -f .env ] || { echo ".env missing"; exit 1; }
env_value() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
K6_USER=$(env_value INITIAL_ADMIN_USERNAME); K6_PASS=$(env_value INITIAL_ADMIN_PASSWORD); export K6_USER K6_PASS
BASE_URL="http://localhost:$(env_value WEB_PORT || true)"
[ "$BASE_URL" = "http://localhost:" ] && BASE_URL="http://localhost:8080"
OUT="tests/perf/results/$(date -u +%Y%m%d-%H%M%S)"
mkdir -p "$OUT"
k6() { docker run --rm --network host -e K6_USER -e K6_PASS -e BASE_URL="$BASE_URL" \
  -v "$PWD/tests/perf:/scripts:ro" -v "$PWD/$OUT:/out" grafana/k6:0.54.0 run --quiet "$@"; }

{
  echo "# Seisra performance run $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo; echo "## Host"; nproc | sed 's/^/CPU cores: /'; free -h | sed -n 2p; docker compose ps --format '{{.Service}} {{.Status}}' | sort | uniq -c
  echo; echo "## PT-01/PT-02 API read (k6)"
  k6 --summary-export=/out/api.json /scripts/api_read.js 2>&1 | tail -40 || true
  echo; echo "## PT-03 WebSocket 100 clients (k6)"
  k6 --summary-export=/out/ws.json /scripts/ws_clients.js 2>&1 | tail -25 || true
  echo; echo "## PT-04/PT-05 Pipeline latency and Workbench duration"
  docker compose cp tests/perf/pipeline_stats.py api:/app/pipeline_stats.py >/dev/null
  docker compose exec -T api python3 /app/pipeline_stats.py 24
  echo; echo "## PT-06 Ingest backlog and resources"
  docker compose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group seisra-p-pick-consumer 2>/dev/null | awk 'NR>1 && $6 != "" {lag+=$6; n++} END {print "p-pick consumer lag total:", lag, "over", n, "partitions"}'
  docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}' | sort
} | tee "$OUT/summary.md"
echo "Saved: $OUT/summary.md"
