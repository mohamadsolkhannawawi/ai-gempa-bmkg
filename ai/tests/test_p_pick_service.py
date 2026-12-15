from unittest import mock

import fakeredis
import mongomock
from bson import ObjectId
import numpy as np
from obspy import UTCDateTime

from conftest import load_worker

pick_service = load_worker("p-pick/service/pick_service.py", "pick_service")
from seisra_pipeline.buffer import StationBuffer  # noqa: E402
from seisra_pipeline.profiles import params  # noqa: E402

PICK = UTCDateTime("2026-12-04T01:00:10")


class DonePool:
    def apply_async(self, func, args):
        return mock.Mock(get=lambda timeout=None: 0)


def test_waveform_does_not_force_full_gc_for_every_message(monkeypatch):
    import gc

    monkeypatch.setattr(pick_service, "station_col", mock.Mock())
    monkeypatch.setattr(pick_service, "buffer", mock.Mock())
    # A Workbench run with an external pick still buffers every component.
    data = dict(network="AU", station="DRS", channel="BHZ", location="00", starttime=str(PICK),
                endtime=str(PICK + 4.95), npts=100, sampling_rate=20, delta=0.05, waveform=list(range(100)),
                pipeline_ctx={"source": "sandbox", "org_ids": [str(ObjectId())], "run_id": "run_gctest",
                              "stages": ["phase_arrival"]})
    with mock.patch.object(gc, "collect") as collect:
        assert pick_service.task(data) == 0
        collect.assert_not_called()
    pick_service.buffer.append.assert_called_once()


def test_station_ids_are_scoped_to_run_or_live_lane(monkeypatch):
    collection = mongomock.MongoClient().test.station
    monkeypatch.setattr(pick_service, "station_col", collection)
    org, other = ObjectId(), ObjectId()
    foreign, shared, own = collection.insert_many([
        {"network": "GE", "code": "BKB", "owner_org_id": owner} for owner in (other, None, org)
    ]).inserted_ids
    directory = mock.Mock()
    directory.lanes.return_value = [{"stations": [shared]}]
    monkeypatch.setattr(pick_service, "lanes", directory)
    data = {"network": "GE", "station": "BKB"}
    assert pick_service.waveform_station(data)["_id"] == shared
    data["pipeline_ctx"] = {"source": "sandbox", "org_ids": [str(org)]}
    assert pick_service.waveform_station(data)["_id"] == own
    data["station_id"] = str(shared)
    assert pick_service.waveform_station(data)["_id"] == shared
    data["station_id"] = str(foreign)
    assert pick_service.waveform_station(data) is None


def test_predict_reports_success_for_every_request(monkeypatch):
    monkeypatch.setattr(pick_service, "_init_clients", lambda: None)
    monkeypatch.setattr(pick_service, "pool", DonePool())
    client = pick_service.app.test_client()
    for _ in range(pick_service.MAX_WORKERS + 3):
        assert client.post("/predict", json={"network": "IA", "station": "MNAI"}).get_json()["success"] is True


def filled_buffer(components="ZNE"):
    buffer = StationBuffer(fakeredis.FakeRedis())
    rng = np.random.default_rng(0)
    for comp in components:
        samples = rng.normal(0, 1, 600)
        samples[300:] += 30 * np.sin(np.arange(300) / 2)  # onset 15 s after the buffer start
        buffer.append("live", "IA.AAA", comp, PICK - 15, samples.tolist())
    return buffer


def test_rolling_pick_window_skips_duplicates_and_expires_old_packets():
    from obspy import Trace

    client = fakeredis.FakeRedis()
    key = "test:ai_pick_AU.DRS.00.BHZ"

    def send(t):
        trace = Trace(np.zeros(100), header=dict(network="AU", station="DRS", location="00",
                                               channel="BHZ", starttime=t, sampling_rate=20))
        return pick_service.single_channel_processing(trace, 200, 100, 2, client, prefix="test:")

    send(PICK)
    assert send(PICK) == ({}, [])
    assert client.xlen(key) == 1
    send(PICK + 5)
    send(PICK + 10)
    assert client.xlen(key) == 3
    send(PICK + 700)
    assert client.xlen(key) == 1


class FakeModel:
    def __init__(self, probability):
        self.probability = probability

    def predict(self, x, verbose=0):
        assert x.shape == (1, 160, 3)
        return np.array([[self.probability]])


def test_low_tier_keeps_the_bare_aic_pick():
    pick = pick_service.enrich_pick(str(PICK), params("p_pick", "low"), filled_buffer("Z"), "live", "IA.AAA", None)
    assert set(pick) == {"timestamp", "window", "window_start"}  # no SNR, confidence or quality


def test_medium_adds_snr_only():
    pick = pick_service.enrich_pick(str(PICK), params("p_pick", "medium"), filled_buffer(), "live", "IA.AAA", None)
    assert pick["snr_db"] > 10 and "confidence" not in pick and "pick_quality" not in pick
    assert len(pick["window"]["Z"]) == 160


def test_high_keeps_picks_the_cnn_confirms():
    p = params("p_pick", "high")
    assert pick_service.enrich_pick(str(PICK), p, filled_buffer(), "live", "IA.AAA", lambda: FakeModel(0.2)) is None
    pick = pick_service.enrich_pick(str(PICK), p, filled_buffer(), "live", "IA.AAA", lambda: FakeModel(0.9))
    assert pick["confidence"] == 0.9 and pick["pick_quality"] in "ABC" and "uncertainty_sec" not in pick


def test_extra_high_needs_three_components_and_reports_uncertainty():
    p = params("p_pick", "extra_high")
    assert pick_service.enrich_pick(str(PICK), p, filled_buffer("Z"), "live", "IA.AAA", lambda: FakeModel(0.9)) is None
    pick = pick_service.enrich_pick(str(PICK), p, filled_buffer(), "live", "IA.AAA", lambda: FakeModel(0.9))
    assert pick["uncertainty_sec"] >= 0.05


def test_buffer_trims_overlap_and_reads_windows():
    buffer = StationBuffer(fakeredis.FakeRedis())
    buffer.append("live", "S", "Z", PICK, [1.0] * 100)
    buffer.append("live", "S", "Z", PICK + 4, [2.0] * 100)  # overlaps the last 20 samples: those are kept
    window = buffer.window("live", "S", PICK, 180, pad=False)["Z"]
    assert len(window) == 180 and window[99] == 1.0 and window[100] == 2.0
    assert buffer.end_time("live", "S") == PICK + 9


def test_flat_window_gives_no_pick_instead_of_crashing():
    # a gap filled with a constant has no finite AIC; it used to raise and drop the whole trace
    detect_pick = pick_service.single_channel_processing.__globals__["detect_pick"]

    segments = np.zeros((6, 160))
    assert not detect_pick(segments, 4, 500).any()
