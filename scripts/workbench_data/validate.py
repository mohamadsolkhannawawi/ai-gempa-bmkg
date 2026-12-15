"""Exercise Workbench upload, runner, AIC picking and association locally.

Run after prepare.py with the same directory and the repo's Python test environment:
    python scripts/workbench_data/validate.py ../bahan-workbench

No live services are used. Kafka, MongoDB and Redis are in memory. The run stops
before Phase Arrival and LocMag inference. The fake producer records real messages.
"""
import argparse
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
from bson import ObjectId

from prepare import ROOT

sys.path[:0] = [str(ROOT / "ai/tests"), str(ROOT / "services/api"), str(ROOT / "services/runner")]
from conftest import FakeProducer, load_worker  # noqa: E402
from services import run_service  # noqa: E402
from services.pipeline_service import compile_spec  # noqa: E402
from services.pricing_service import PricingService, preset_spec  # noqa: E402

picker = load_worker("p-pick/service/pick_service.py", "pick_service")
assoc = load_worker("association/association_consumer.py", "association_consumer")
with patch("pymongo.MongoClient", return_value=assoc.mongodb_client):
    import runner


class Recorder(FakeProducer):
    def send(self, *args, **kwargs):
        super().send(*args, **kwargs)
        return Mock()  # the worker registers a Kafka error callback on this future


def replay(run, stream):
    ctx = runner.context(run)
    picker.redis_client = assoc.redis_client
    picker.buffer = picker.StationBuffer(picker.redis_client)
    picker.station_col = runner.db.station
    picker.pick_col = runner.db.pick
    picker.producer = Recorder()
    assoc.producer = Recorder()
    if "p_pick" in ctx["stages"]:
        for _, msg in runner.chunks(stream):
            if picker.task({**msg, "pipeline_ctx": ctx}) != 0:
                raise RuntimeError(f"P-Pick failed at {msg['starttime']}")
    messages = [json.loads(body) for topic, body in picker.producer.sent if topic == runner.PICK_TOPIC]
    pick_ids = {}
    messages += [msg for _, topic, msg in runner.external_picks(run, ctx, stream, pick_ids) if topic == runner.PICK_TOPIC]
    for msg in messages:
        assoc.consume_pick(msg)
    clusters = [json.loads(body)[0] for topic, body in assoc.producer.sent if topic == runner.CLUSTER_TOPIC]
    external = [msg[0] for _, _, msg in runner.external_clusters(run, ctx, stream, pick_ids)]
    picks = [p for msg in messages for p in msg["picks"]]
    if not picks or ("association" in ctx["stages"] and not clusters):
        raise ValueError("No picks or no associated cluster")
    if run["spec"]["locmag"]["enabled"] and "association" not in ctx["stages"]:
        stored = runner.db.pick.count_documents({"run_id": run["run_id"]})
        if len(external) != 1 or external[0]["n_stations"] != 5 or stored != 5:
            raise ValueError("Incomplete catalogue cluster or duplicated picks")
        if {p["_id"] for p in external[0]["picks"]} != {p["_id"] for p in picks}:
            raise ValueError("Catalogue cluster references different pick IDs")
    return {
        "detector_picks": sum(not p.get("external") for p in picks),
        "imported_picks": sum(bool(p.get("external")) for p in picks),
        "stored_picks": runner.db.pick.count_documents({"run_id": run["run_id"]}),
        "associated_groups": [[p["station"] for p in group["picks"]] for group in clusters],
        "imported_groups": [[p["station"] for p in group["picks"]] for group in external],
    }


def check(path, org):
    with path.open("rb") as f:
        _, directory = run_service.save_upload(org, path.name, f)
    summary = run_service.summarise_upload(directory)
    missing = run_service.unknown_stations(runner.db, org, summary, directory)
    if missing:
        raise ValueError(f"Missing stations after processing ZIP 01: {missing}")
    spec = preset_spec("standard")
    if summary["picks_csv"]:
        spec["p_pick"] = {"enabled": False}
    if summary["clusters_csv"]:
        spec["association"] = {"enabled": False}
        spec["phase_arrival"] = {"enabled": False}
    if path.suffix == ".sac":
        spec = {s: (entry if s == "p_pick" else {"enabled": False}) for s, entry in preset_spec("hemat").items()}
    inputs = {"picks": summary["picks_csv"], "clusters": summary["clusters_csv"]}
    compiled = compile_spec(spec, PricingService(), "workbench", inputs=inputs)
    if not compiled["valid"]:
        raise ValueError(compiled["errors"])
    run = {"run_id": path.name[:2], "org_id": org, "source_type": "upload", "inputs": {"dir": directory}, "spec": spec}
    stream = runner.load_stream(run)
    for trace in stream:
        if trace.stats.sampling_rate != runner.SAMPLE_RATE or not np.isfinite(trace.data).all() or np.ptp(trace.data) == 0:
            raise ValueError(f"Invalid samples in {trace.id}")
    with redirect_stdout(io.StringIO()):
        result = replay(run, stream)
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "formats": sorted({tr.stats._format for tr in stream}),
        "trace_count": len(stream),
        "summary": summary,
        "tiers": runner.context(run)["tiers"],
        **result,
    }


def validate(output):
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Choose a directory outside the checkout")
    report = {"scope": "Offline upload, compile, runner, P-Pick and Association only", "files": {}}
    org = ObjectId()
    with tempfile.TemporaryDirectory() as tmp:
        run_service.UPLOAD_ROOT = tmp
        for path in sorted((output / "unggahan").glob("[0-9][0-9]-palu-*")):
            info = check(path, org)
            report["files"][path.name] = info
            print(path.name, info["trace_count"], info["detector_picks"], info["imported_picks"],
                  info["associated_groups"], info["imported_groups"], flush=True)
    if len(report["files"]) != 8:
        raise ValueError("Expected all eight Palu uploads")
    (output / "validasi-lokal.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    validate(parser.parse_args().output.resolve())
