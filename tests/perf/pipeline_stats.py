"""PT-04/PT-05: pipeline latency and Workbench run duration from MongoDB (runs in the api container).

    docker compose cp tests/perf/pipeline_stats.py api:/app/pipeline_stats.py
    docker compose exec -T api python3 /app/pipeline_stats.py [hours]

Latency per stage comes from execution_meta.latency_ms of live results (NFR5); run duration
from analysis_runs started_at/finished_at. Prints a Markdown table.
"""
import statistics
import sys
from datetime import datetime, timedelta

sys.path.insert(0, "/app")
from configuration.database import get_db  # noqa: E402

hours = int(sys.argv[1]) if len(sys.argv) > 1 else 24
since = datetime.utcnow() - timedelta(hours=hours)
db = get_db()


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p / 100 * (len(values) - 1))))] if values else None


def row(label, values, unit="ms"):
    if not values:
        return f"| {label} | 0 | – | – | – |"
    return f"| {label} | {len(values)} | {statistics.median(values):.0f} {unit} | {pct(values, 95):.0f} {unit} | {max(values):.0f} {unit} |"


print(f"Live results since {since:%Y-%m-%d %H:%M} UTC ({hours} h)\n")
print("| Tahap | n | p50 | p95 | maks |\n|---|---|---|---|---|")
for collection, stage in (("pick", "p_pick"), ("arrival", "phase_arrival"), ("cluster", "association"), ("event", "locmag")):
    docs = db[collection].find({"source": {"$ne": "sandbox"}, "created_at": {"$gte": since},
                                f"execution_meta.latency_ms.{stage}": {"$exists": True}},
                               {f"execution_meta.latency_ms.{stage}": 1})
    print(row(stage, [d["execution_meta"]["latency_ms"][stage] for d in docs]))

events = db.event.find({"source": {"$ne": "sandbox"}, "created_at": {"$gte": since}}, {"execution_meta.latency_ms": 1})
totals = [sum(v for v in (e.get("execution_meta", {}).get("latency_ms") or {}).values() if isinstance(v, (int, float))) for e in events]
print(row("total waveform -> event (jumlah tahap)", [t for t in totals if t]))

runs = db.analysis_runs.find({"status": "done", "finished_at": {"$gte": since}}, {"started_at": 1, "finished_at": 1, "progress.traces": 1})
durations = [(r["finished_at"] - r["started_at"]).total_seconds() for r in runs if r.get("started_at")]
print(row("durasi run Workbench", durations, "s"))
print(f"\nPick live per jam: {db.pick.count_documents({'source': {'$ne': 'sandbox'}, 'created_at': {'$gte': since}}) / hours:.1f}")
