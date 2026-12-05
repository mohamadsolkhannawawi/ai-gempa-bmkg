from unittest import mock

import fakeredis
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
