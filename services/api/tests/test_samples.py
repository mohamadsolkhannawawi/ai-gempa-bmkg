"""The samples/ package (PRD D12) passes, or is rejected by, the real Workbench upload checks."""
import io
import zipfile
from pathlib import Path

import pytest

from services import run_service
from services.run_service import RunError, save_upload, summarise_upload

SAMPLES = Path(__file__).resolve().parents[3] / "samples"


@pytest.fixture(autouse=True)
def upload_root(tmp_path, monkeypatch):
    monkeypatch.setattr(run_service, "UPLOAD_ROOT", str(tmp_path))


def upload(name, data=None):
    data = data if data is not None else (SAMPLES / name).read_bytes()
    _, directory = save_upload("org", name, io.BytesIO(data))
    return summarise_upload(directory)


@pytest.mark.parametrize("name", ["palu-2018-mseed.zip", "palu-2018-sac.zip", "regional-live-stations.zip"])
def test_event_packages_carry_three_components_and_stations_csv(name):
    summary = upload(name)
    assert summary["stations_csv"] and len(summary["stations"]) >= 5
    assert all(s["components"] == ["E", "N", "Z"] for s in summary["stations"])


def test_single_station_vertical_only_and_noise_files():
    assert len(upload("single-station.mseed")["stations"]) == 1
    assert {c for s in upload("vertical-only.mseed")["stations"] for c in s["components"]} == {"Z"}
    assert upload("noise-only.mseed")["station_hours"] > 0


def test_picks_and_clusters_are_found_next_to_the_waveform():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        with zipfile.ZipFile(SAMPLES / "palu-2018-mseed.zip") as palu:
            z.writestr("palu-2018.mseed", palu.read("palu-2018.mseed"))
        z.write(SAMPLES / "picks.csv", "picks.csv")
        z.write(SAMPLES / "clusters.csv", "clusters.csv")
    summary = upload("flow-e.zip", buffer.getvalue())
    assert summary["picks_csv"] and summary["clusters_csv"]


@pytest.mark.parametrize("name", ["invalid.zip", "traversal.zip"])
def test_broken_and_unsafe_zips_are_rejected(name):
    with pytest.raises(RunError):
        upload(name)


@pytest.mark.parametrize("name, fmt", [("stations-import.csv", "csv"), ("stations.xml", "stationxml")])
def test_station_import_samples_are_valid(name, fmt):
    from routes.station_org_routes import _clean, _rows_from

    rows = _rows_from({"format": fmt, "content": (SAMPLES / name).read_text(encoding="utf-8")})
    assert len(rows) >= 2 and all(_clean(r)["channel"] for r in rows)
