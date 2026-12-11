#!/usr/bin/env sh
# Performance tests for the release document (PTD). From the repo root on the server:
#   sh tests/perf/run_perf.sh
# Uses the grafana/k6 image (nothing to install), the admin account from .env (passed to the
# container as environment, never as arguments), and writes tests/perf/results/<time>/.
# Every step runs even if an earlier one fails; failures print "FAILED: <step>".
set -eu
[ -f .env ] || { echo ".env missing"; exit 1; }
env_value() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
K6_USER=$(env_value INITIAL_ADMIN_USERNAME); K6_PASS=$(env_value INITIAL_ADMIN_PASSWORD); export K6_USER K6_PASS
BASE_URL="http://localhost:$(env_value WEB_PORT || true)"
[ "$BASE_URL" = "http://localhost:" ] && BASE_URL="http://localhost:8080"
GROUP=$(env_value p_pick_consumer_group); GROUP=${GROUP:-seisra-p-pick-consumer}
OUT="${PERF_OUT:-tests/perf/results/$(date -u +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"
k6() { docker run --rm --network host --user "$(id -u):$(id -g)" -e K6_USER -e K6_PASS -e BASE_URL="$BASE_URL" \
  -v "$PWD/tests/perf:/scripts:ro" -v "$PWD/$OUT:/out" grafana/k6:0.54.0 run --quiet "$@"; }

# Ingest backlog and resource use at one moment of the run.
sample() {
  echo; echo "### Sampel: $1 ($(date -u +%H:%M:%SZ))"
  docker compose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server localhost:9092 \
    --describe --group "$GROUP" 2>/dev/null \
    | awk '$6 ~ /^[0-9]+$/ {lag+=$6; n++} END {print "p-pick consumer lag total:", lag+0, "over", n+0, "partitions"}'
  echo "loadavg: $(cat /proc/loadavg 2>/dev/null || echo n/a)"
  docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}' | sort || echo "FAILED: docker stats"
}

# Key numbers from the k6 summary exports, as one Markdown table.
summary() {
  python3 - "$OUT" <<'PY' || echo "(Ringkasan dilewati: python3 tidak ada atau JSON k6 tidak terbaca)"
import json, os, sys

def load(name):
    try:
        with open(os.path.join(sys.argv[1], name)) as f:
            return json.load(f)["metrics"]
    except (OSError, ValueError, KeyError):
        return {}

def ms(m, k):
    return f"{m[k]:.0f}" if isinstance(m.get(k), (int, float)) else "-"

api, ws = load("api.json"), load("ws.json")
print("| Endpoint | avg ms | p90 ms | p95 ms | maks ms | gagal |\n|---|---|---|---|---|---|")
rows = [(k[len("http_req_duration{name:"):-1], k) for k in sorted(api) if k.startswith("http_req_duration{name:")]
for label, key in rows + [("semua (PT-02)", "http_req_duration{test:PT-02}")]:
    m = api.get(key, {})
    failed = api.get(key.replace("http_req_duration", "http_req_failed"), {}).get("value")
    rate = f"{failed * 100:.2f}%" if isinstance(failed, (int, float)) else "-"
    print(f"| {label} | {ms(m, 'avg')} | {ms(m, 'p(90)')} | {ms(m, 'p(95)')} | {ms(m, 'max')} | {rate} |")
print(f"\nvus_max API: {api.get('vus_max', {}).get('max', '-')}")
connected = ws.get("ws_connected", {})
print(f"WebSocket terhubung: {connected.get('passes', '-')} dari {connected.get('passes', 0) + connected.get('fails', 0)}"
      f" (rate {connected.get('value', '-')}), ws_connecting p95: {ms(ws.get('ws_connecting', {}), 'p(95)')} ms,"
      f" ditutup 4401: {ws.get('ws_closes{code:4401}', {}).get('count', 0)}")
PY
}

{
  echo "# Seisra performance run $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo; echo "## Host"; nproc | sed 's/^/CPU cores: /'; free -h | sed -n 2p
  docker compose ps --format '{{.Service}} {{.Status}}' | sort | uniq -c || echo "FAILED: compose ps"
  echo; echo "## PT-06 Ingest backlog and resources"
  sample "sebelum uji"
  echo; echo "## PT-01/PT-02 API read (k6)"
  k6 --summary-export=/out/api.json /scripts/api_read.js 2>&1 || echo "FAILED: PT-01/PT-02 (k6 run or threshold)"
  sample "setelah PT-02"
  echo; echo "## PT-03 WebSocket 100 clients (k6)"
  k6 --summary-export=/out/ws.json /scripts/ws_clients.js 2>&1 || echo "FAILED: PT-03 (k6 run or threshold)"
  echo; echo "## PT-04/PT-05 Pipeline latency and Workbench duration"
  docker compose exec -T api python3 - 24 < tests/perf/pipeline_stats.py || echo "FAILED: PT-04/PT-05 pipeline_stats"
  sample "akhir"
  echo; echo "## Ringkasan"
  summary
} | tee "$OUT/summary.md"
echo "Saved: $OUT/summary.md"
