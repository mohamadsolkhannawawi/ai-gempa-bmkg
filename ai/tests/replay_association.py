"""Offline replay of the Palu 2018 picks through the association worker (finding F-01).

The picks (`data/palu/picks_medium.json`, p_pick medium on samples/palu-2018) are fed in 127
delivery orders: as produced, sorted by time, every station permutation, and five
Kafka-like interleavings of the 4 `waveform_seedlink` partitions keyed by NET.STA. For each
association tier it counts the orders that give exactly one cluster near the real origin time.

Run: .venv/Scripts/python ai/tests/replay_association.py medium high extra_high
Takes a few minutes; not collected by pytest."""
import csv
import itertools
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from conftest import ctx, load_worker  # noqa: E402
from bson import ObjectId  # noqa: E402
from kafka.partitioner.default import murmur2  # noqa: E402
from obspy import UTCDateTime  # noqa: E402

DATA = HERE / "data" / "palu"
T0 = UTCDateTime("2018-09-28T10:02:43.48")  # catalogue origin time
PARTITIONS = 4

assoc = load_worker("association/association_consumer.py", "association_consumer")
msgs = json.loads((DATA / "picks_medium.json").read_text())
with open(DATA / "stations.csv", newline="") as f:
    rows = list(csv.DictReader(f))
ids = {r["code"]: f"6b00000000000000000000{i:02d}" for i, r in enumerate(rows)}

stations = sorted({m["station"] for m in msgs})
orders = [msgs, sorted(msgs, key=lambda m: m["picks"][0]["timestamp"])]
orders += [[m for s in perm for m in msgs if m["station"] == s] for perm in itertools.permutations(stations)]
part = {s: (murmur2(f"GE.{s}".encode()) & 0x7FFFFFFF) % PARTITIONS for s in stations}
rng = random.Random(0)
for _ in range(5):
    queues = {p: [m for m in msgs if part[m["station"]] == p] for p in sorted(set(part.values()))}
    order, batch = [], rng.choice([2, 5, 10, 20])
    while any(queues.values()):
        for p in queues:
            order += queues[p][:batch]
            queues[p] = queues[p][batch:]
    orders.append(order)

for tier in sys.argv[1:] or ["medium"]:
    the_ctx = ctx(lane="run-1", source="sandbox", run_id="run-1", p_pick="medium", association=tier)
    exact_one, false_total, real_hist, worst_ms = 0, 0, Counter(), 0.0
    for order in orders:
        assoc.redis_client.flushall()
        assoc.db.station.delete_many({})
        for r in rows:
            assoc.db.station.insert_one({"_id": ObjectId(ids[r["code"]]), "network": r["network"], "code": r["code"],
                                         "latitude": float(r["latitude"]), "longitude": float(r["longitude"])})
        before = len(assoc.producer.sent)
        for m in order:
            t = time.perf_counter()
            assoc.consume_pick({**m, "station_id": ids[m["station"]], "pipeline_ctx": the_ctx})
            worst_ms = max(worst_ms, (time.perf_counter() - t) * 1000)
        clusters = [json.loads(v)[0] for topic, v in assoc.producer.sent[before:] if topic == "cluster"]
        real = [c for c in clusters if abs(UTCDateTime(c["origin_time"][0]) - T0) <= 30]
        exact_one += len(real) == 1
        false_total += len(clusters) - len(real)
        real_hist[len(real)] += 1
    print(f"{tier}: orders={len(orders)} exactly-one-real={exact_one} real-count-hist={dict(real_hist)} "
          f"false-total={false_total} worst-msg-ms={worst_ms:.0f}")
