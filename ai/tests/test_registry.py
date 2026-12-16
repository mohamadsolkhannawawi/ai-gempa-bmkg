"""Model registry and the tier fields a result could not compute (DESIGN §5.4, PRD D10)."""
import copy

from bson import ObjectId

from conftest import ctx, load_worker
from seisra_pipeline import registry
from seisra_pipeline.meta import execution_meta
from seisra_pipeline.profiles import profiles, unavailable

association = load_worker("association/association_consumer.py", "association_consumer_registry")


def test_unavailable_lists_only_missing_tier_fields():
    assert unavailable("p_pick", "low", {}, "no_window") == {}  # low reports no extra field
    assert unavailable("locmag", "high", {"erh_km": 1.2}, "min_stations") == {"erz_km": "min_stations", "mag_uncertainty": "min_stations"}
    assert unavailable("phase_arrival", "extra_high", {}, "s_single_band", only=("dt_s",)) == {"dt_s": "s_single_band"}


def test_execution_meta_records_unavailable_fields_and_latency():
    meta = execution_meta(ctx(locmag="high"), "locmag", unavailable={"erz_km": "min_stations"}, latency_ms=12.345)
    assert meta["unavailable"] == {"locmag": {"erz_km": "min_stations"}} and meta["latency_ms"] == {"locmag": 12.3}
    plain = execution_meta(ctx(locmag="high"), "locmag")
    assert "unavailable" not in plain and "latency_ms" not in plain and "simulated" not in plain


def test_profiles_carry_no_simulation():
    assert "simulation" not in profiles() and "scenario" not in profiles()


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


def test_association_extra_high_computes_its_score():
    association.cluster_col.delete_many({})
    for i, code in enumerate(("AAA", "BBB", "CCC")):
        association.db.station.update_one({"network": "IA", "code": code},
                                          {"$set": {"latitude": -7.0 - 0.2 * i, "longitude": 110.0 + 0.2 * i}}, upsert=True)
    the_ctx = ctx(source="sandbox", run_id="run-x", lane="run-x", p_pick="medium", association="extra_high")
    for i, code in enumerate(("AAA", "BBB", "CCC")):
        station_id = association.db.station.find_one({"network": "IA", "code": code})["_id"]
        association.consume_pick({"station_id": str(station_id), "network": "IA", "station": code, "pipeline_ctx": the_ctx,
                                  "picks": [{"_id": str(ObjectId()), "timestamp": f"2026-12-04T01:00:{10 + i:02d}Z"}]})
    saved = association.cluster_col.find_one({"run_id": "run-x"})
    # DBSCAN chains neighbours, so the outer picks can lie beyond eps of the median origin
    assert saved["n_stations"] == 3 and 0 < saved["association_score"] <= 1
    assert "association_probability" not in saved and "unavailable" not in saved["execution_meta"]
    assert "latency_ms" in saved["execution_meta"]
