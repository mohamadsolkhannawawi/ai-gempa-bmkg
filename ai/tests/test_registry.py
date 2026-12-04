"""Model registry and simulated tier output (DESIGN §5.4, PRD D9)."""
import copy

from bson import ObjectId

from conftest import ctx, load_worker
from seisra_pipeline import registry
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import profiles

association = load_worker("association/association_consumer.py", "association_consumer_registry")


def test_live_is_never_simulated_without_the_demo_flag(monkeypatch):
    monkeypatch.delenv("SIMULATE_TIERS", raising=False)
    doc = {}
    assert registry.simulate(ctx(locmag="high"), "locmag", doc, "c1") == [] and doc == {}


def test_demo_flag_simulates_live(monkeypatch):
    monkeypatch.setenv("SIMULATE_TIERS", "1")
    doc = {}
    added = registry.simulate(ctx(locmag="high"), "locmag", doc, "c1")
    assert set(added) == {"erh_km", "erz_km", "mag_uncertainty"} and 3 <= doc["erh_km"] <= 15


def test_sandbox_fills_only_missing_fields_and_is_deterministic():
    the_ctx = ctx(source="sandbox", run_id="r1", locmag="extra_high")
    real = {"erh_km": 1.23}
    added = registry.simulate(the_ctx, "locmag", real, "c1")
    assert real["erh_km"] == 1.23 and "erh_km" not in added  # a computed value is never replaced
    assert set(real["error_ellipse"]) == {"major_km", "minor_km", "azimuth_deg"} and real["confidence_level"] == 0.9
    again = {"erh_km": 1.23}
    registry.simulate(the_ctx, "locmag", again, "c1")
    assert again == real


def test_tiers_differ_and_low_adds_nothing():
    sandbox = dict(source="sandbox", run_id="r1")
    low, xh = {}, {}
    assert registry.simulate(ctx(**sandbox, p_pick="low"), "p_pick", low, "s|t") == [] and low == {}
    registry.simulate(ctx(**sandbox, p_pick="extra_high"), "p_pick", xh, "s|t")
    assert {"confidence", "pick_quality", "snr_db", "uncertainty_sec"} <= set(xh)


def test_phase_arrival_profile_is_per_phase():
    the_ctx = ctx(source="sandbox", run_id="r1", phase_arrival="extra_high")
    p, s = {}, {}
    registry.simulate(the_ctx, "phase_arrival", p, "pk", part="P")
    registry.simulate(the_ctx, "phase_arrival", s, "pk", part="S")
    assert set(p) == {"dt_p"} and set(s) == {"dt_s"}
    assert registry.simulate(the_ctx, "phase_arrival", {}, "pk") == []  # no part: nothing applies


def test_execution_meta_records_simulated_fields_latency_and_scenario():
    meta = execution_meta(ctx(source="sandbox", locmag="high"), "locmag", simulated=["erz_km", "erh_km"],
                          latency_ms=12.345, scenario=True)
    assert meta["simulated"] == {"locmag": ["erh_km", "erz_km"]} and meta["latency_ms"] == {"locmag": 12.3}
    assert meta["scenario"] is True
    plain = execution_meta(ctx(locmag="high"), "locmag")
    assert "simulated" not in plain and "latency_ms" not in plain and "scenario" not in plain


def test_registered_model_file_and_python_adapter(tmp_path, monkeypatch):
    cfg = copy.deepcopy(profiles())
    cfg["models"] = {"locmag": {"high": {"file": "locmag_high.h5", "model_id": "locmag-v2"}},
                     "association": {"high": {"entry": "my_assoc:run"}},
                     "p_pick": {"high": {"file": "missing.h5"}}}
    (tmp_path / "locmag_high.h5").write_bytes(b"x")
    (tmp_path / "my_assoc.py").write_text("def run(ctx, params, candidates):\n    return 'custom'\n")
    monkeypatch.setattr(registry, "profiles", lambda: cfg)
    monkeypatch.setattr(registry, "MODELS_DIR", str(tmp_path))
    assert registry.keras_path("locmag", "high", "builtin.h5") == str(tmp_path / "locmag_high.h5")
    assert registry.keras_path("locmag", "medium", "builtin.h5") == "builtin.h5"
    assert registry.keras_path("p_pick", "high", "builtin.h5") == "builtin.h5"  # file absent: builtin
    assert registry.variant("locmag", "high", "cnn_multi_station") == "locmag-v2[high]"
    assert registry.adapter("association", "high")(None, None, None) == "custom"
    assert registry.adapter("association", "medium") is None


def test_association_extra_high_is_usable_and_simulated_in_workbench():
    association.cluster_col.delete_many({})
    for i, code in enumerate(("AAA", "BBB", "CCC")):
        association.db.station.update_one({"network": "IA", "code": code},
                                          {"$set": {"latitude": -7.0 - 0.2 * i, "longitude": 110.0 + 0.2 * i}}, upsert=True)
    the_ctx = ctx(source="sandbox", run_id="run-x", lane="run-x", p_pick="medium", association="extra_high")
    for i, code in enumerate(("AAA", "BBB", "CCC")):
        association.consume_pick({"station_id": str(ObjectId()), "network": "IA", "station": code, "pipeline_ctx": the_ctx,
                                  "picks": [{"_id": str(ObjectId()), "timestamp": f"2026-12-04T01:00:{10 + i:02d}Z"}]})
    saved = association.cluster_col.find_one({"run_id": "run-x"})
    assert saved["n_stations"] == 3 and 0.8 <= saved["association_probability"] <= 0.99
    assert saved["execution_meta"]["simulated"] == {"association": ["association_probability"]}
    assert "latency_ms" in saved["execution_meta"]
