import json
import time

import numpy as np
from bson import ObjectId
from obspy import UTCDateTime

from conftest import ctx, load_worker

arrival = load_worker("phase-arrival/phase-arrival_consumer.py", "phase_arrival_consumer")
PICK = UTCDateTime("2026-12-04T01:00:10")


def message(the_ctx):
    return {"type": "pick", "scope": "live", "pick_id": str(ObjectId()), "station_id": str(ObjectId()),
            "network": "IA", "station": "AAA", "timestamp": str(PICK), "pipeline_ctx": the_ctx}


def synthetic(seconds=40, p_at=15.0, s_at=22.0):
    """Noise with a P onset on Z and a stronger S onset on N/E, sampled at 20 Hz."""
    rng = np.random.default_rng(1)
    t = np.arange(int(seconds * 20)) / 20
    def burst(onset, amp, freq):
        return np.where(t >= onset, amp * np.sin(2 * np.pi * freq * (t - onset)) * np.exp(-(t - onset) / 4), 0.0)
    z = rng.normal(0, 1, t.size) + burst(p_at, 40, 5)
    n = rng.normal(0, 1, t.size) + burst(p_at, 8, 5) + burst(s_at, 80, 2)
    e = rng.normal(0, 1, t.size) + burst(p_at, 8, 5) + burst(s_at, 80, 2.5)
    return {"Z": z, "N": n, "E": e}


def test_low_reports_p_only_straight_away():
    arrival.consume(json.dumps(message(ctx(p_pick="low", phase_arrival="low"))))
    topic, value = arrival.producer.sent[-1]
    picks = json.loads(value)["picks"]
    assert [p["type"] for p in picks] == ["P"] and picks[0]["p_source"] == "p_pick"


def test_without_horizontal_components_no_s_is_reported():
    params = arrival.stage_params(ctx(phase_arrival="medium"), "phase_arrival")
    out = arrival.refine(message(ctx(phase_arrival="medium")), params, {"Z": np.zeros(600)}, PICK - 5)
    assert [a[0] for a in out] == ["P"]


def test_ar_picker_finds_p_and_s_on_synthetic_data():
    params = arrival.stage_params(ctx(phase_arrival="medium"), "phase_arrival")
    t0 = PICK - 15
    p_time, s_time, dp, ds = arrival.pick_times(synthetic(), params, t0)
    assert abs(p_time - PICK) < 1.0
    assert s_time is not None and s_time > p_time
    assert dp is None  # one band: no spread


def test_high_drops_s_failing_the_sp_check(monkeypatch):
    params = arrival.stage_params(ctx(phase_arrival="high"), "phase_arrival")
    monkeypatch.setattr(arrival, "pick_times", lambda w, p, t0: (PICK, PICK + 0.1, None, None))
    window = {c: np.zeros(600) for c in "ZNE"}
    out = arrival.refine(message(ctx(phase_arrival="high")), params, window, PICK - 5)
    assert [a[0] for a in out] == ["P"]  # S-P of 0.1 s is below sp_min_sec


def test_extra_high_reports_band_spread():
    params = arrival.stage_params(ctx(phase_arrival="extra_high"), "phase_arrival")
    p_time, s_time, dp, ds = arrival.pick_times(synthetic(), params, PICK - 15)
    assert dp is not None and dp >= 0.05


def test_pending_pick_is_processed_once_the_buffer_covers_the_window():
    msg = message(ctx(p_pick="medium", phase_arrival="medium"))
    scope, station_key = arrival.consume(json.dumps(msg))
    data = synthetic(seconds=40, p_at=15.0, s_at=22.0)
    for comp, samples in data.items():
        arrival.buffer.append("live", "IA.AAA", comp, PICK - 15, samples[:200].tolist())  # only 10 s so far
    arrival.evaluate(scope, station_key)
    assert arrival.redis_client.hget(arrival.pending_key(scope, station_key), msg["pick_id"]) is not None
    for comp, samples in data.items():
        arrival.buffer.append("live", "IA.AAA", comp, PICK - 5, samples[200:].tolist())
    arrival.evaluate(scope, station_key)
    assert arrival.redis_client.hget(arrival.pending_key(scope, station_key), msg["pick_id"]) is None
    saved = list(arrival.arrival_col.find({"pick_source_id": ObjectId(msg["pick_id"])}))
    assert {d["phase_type"] for d in saved} >= {"P"}
    assert all(d["execution_meta"]["tiers"]["phase_arrival"] == "medium" for d in saved)


def test_workbench_pick_is_processed_once_the_run_data_stops():
    msg = {**message(ctx(lane="run-9", source="sandbox", run_id="run-9", p_pick="high", phase_arrival="high")), "scope": "run-9"}
    scope, station_key = arrival.consume(json.dumps(msg))
    data = synthetic(seconds=20, p_at=15.0, s_at=18.0)  # the run's data ends 5 s after the pick
    for comp, samples in data.items():
        arrival.buffer.append(scope, station_key, comp, PICK - 15, samples.tolist())
    start = time.time()
    arrival.evaluate(scope, station_key, now=start)
    assert arrival.redis_client.hget(arrival.pending_key(scope, station_key), msg["pick_id"]) is not None
    arrival.evaluate(scope, station_key, now=start + arrival.SANDBOX_STALL_SEC)
    assert arrival.redis_client.hget(arrival.pending_key(scope, station_key), msg["pick_id"]) is None
    assert arrival.arrival_col.count_documents({"pick_source_id": ObjectId(msg["pick_id"])}) >= 1
    assert arrival.SANDBOX_STALL_SEC < 30  # below the runner's QUIET_SEC, so the run counts these arrivals


def test_pending_pick_gives_up_after_timeout():
    msg = message(ctx(p_pick="medium", phase_arrival="medium"))
    scope, station_key = arrival.consume(json.dumps(msg))
    arrival.evaluate(scope, station_key, now=time.time() + arrival.GIVE_UP_SEC + 1)
    assert arrival.redis_client.hget(arrival.pending_key(scope, station_key), msg["pick_id"]) is None



def test_components_of_different_length_are_cut_to_a_common_length():
    params = arrival.stage_params(ctx(phase_arrival="medium"), "phase_arrival")
    w = synthetic()
    p_time, _, _, _ = arrival.pick_times({"Z": w["Z"], "N": w["N"][:500], "E": w["E"][:650]}, params, PICK - 15)
    assert p_time is not None and abs(p_time - PICK) < 1.0


def test_an_ar_picker_crash_does_not_kill_the_worker():
    """A strong onset at the very end of the window makes ObsPy's C picker corrupt the heap
    (exit 134 on riset-01). The worker must survive, report no AR result for that window and
    keep picking afterwards."""
    params = arrival.stage_params(ctx(phase_arrival="medium"), "phase_arrival")
    rng = np.random.default_rng(1)
    bad = {}
    for c in "ZNE":
        x = rng.normal(0, 1, 160)
        x[-20:] += 500 * rng.normal(0, 1, 20)
        bad[c] = x
    for _ in range(3):
        assert arrival.pick_times(bad, params, PICK - 5) == (None, None, None, None)
    p_time, s_time, _, _ = arrival.pick_times(synthetic(), params, PICK - 15)
    assert abs(p_time - PICK) < 1.0 and s_time is not None
