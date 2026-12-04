"""Workbench uploads and runs (DESIGN §4.5, F4.2-F4.4).

Uploads are stored under UPLOAD_ROOT/<org_id>/<upload_id>/ and summarised with ObsPy (headers
only). A run reserves its credits when it is created; the runner service processes it."""
import csv
import io
import os
import secrets
import shutil
import zipfile
from datetime import datetime, timedelta, timezone

from obspy import UTCDateTime, read

UPLOAD_ROOT = os.getenv("UPLOAD_ROOT", "/archive/uploads")
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MAX_ZIP_ENTRIES = 2000
MIN_SECONDS = 30
MAX_SECONDS = 24 * 3600
MAX_SNAPSHOT_MINUTES = 60
WAVEFORM_EXT = (".mseed", ".miniseed", ".sac")
CHANNEL_PREFIXES = ("BH", "HH", "SH")


class RunError(ValueError):
    def __init__(self, code, message, detail=None):
        super().__init__(code)
        self.code, self.message, self.detail = code, message, detail


def now():
    return datetime.now(timezone.utc)


def upload_dir(org_id, upload_id):
    return os.path.join(UPLOAD_ROOT, str(org_id), upload_id)


RUNS_ROOT = os.getenv("RUNS_ROOT", "/archive/runs")
MAX_WAVEFORM_POINTS = 1500
MAX_WAVEFORM_STATIONS = 12


def run_dir(run_id):
    return os.path.join(RUNS_ROOT, run_id)


def run_waveform(run_id, station=None) -> list:
    """The run's input (saved by the runner at 20 Hz), per station and component, reduced to at
    most MAX_WAVEFORM_POINTS min/max pairs so the result page can draw it."""
    path = os.path.join(run_dir(run_id), "input.mseed")
    if not os.path.isfile(path):
        return []
    stream = read(path)
    out = {}
    for trace in stream:
        key = f"{trace.stats.network}.{trace.stats.station}"
        if station and key != station:
            continue
        if key not in out and len(out) >= MAX_WAVEFORM_STATIONS:
            continue
        data = trace.data.astype(float)
        step = max(1, -(-len(data) // MAX_WAVEFORM_POINTS))
        if step > 1:  # keep peaks: min and max of each bucket, alternating
            usable = data[: len(data) // step * step].reshape(-1, step)
            data = [v for lo, hi in zip(usable.min(axis=1), usable.max(axis=1)) for v in (lo, hi)]
            delta = trace.stats.delta * step / 2
        else:
            data, delta = data.tolist(), trace.stats.delta
        out.setdefault(key, {"station": key, "components": {}})["components"][trace.stats.channel[-1]] = {
            "start": str(trace.stats.starttime), "delta": delta, "data": [round(float(v), 3) for v in data]}
    return list(out.values())


def safe_extract(zip_path, target):
    """Extract a zip without leaving `target`: no absolute paths, no `..`, no symlinks."""
    root = os.path.realpath(target)
    total = 0
    with zipfile.ZipFile(zip_path) as archive:
        entries = archive.infolist()
        if len(entries) > MAX_ZIP_ENTRIES:
            raise RunError("VALIDATION_ERROR", f"Zip berisi lebih dari {MAX_ZIP_ENTRIES} file")
        for entry in entries:
            if entry.is_dir():
                continue
            mode = (entry.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise RunError("VALIDATION_ERROR", "Zip tidak boleh berisi symlink")
            name = os.path.basename(entry.filename)
            if not name or entry.filename.startswith(("/", "\\")) or ".." in entry.filename.replace("\\", "/").split("/"):
                raise RunError("VALIDATION_ERROR", f"Nama file tidak aman di zip: {entry.filename}")
            total += entry.file_size
            if total > MAX_UPLOAD_BYTES * 3:
                raise RunError("UPLOAD_TOO_LARGE", "Isi zip terlalu besar setelah diekstrak")
            destination = os.path.realpath(os.path.join(root, name))
            if not destination.startswith(root + os.sep):
                raise RunError("VALIDATION_ERROR", f"Nama file tidak aman di zip: {entry.filename}")
            with archive.open(entry) as src, open(destination, "wb") as dst:
                shutil.copyfileobj(src, dst)


def save_upload(org_id, filename, stream) -> tuple[str, str]:
    """Write the upload to disk with a size limit; returns (upload_id, directory)."""
    name = os.path.basename(filename or "").lower()
    if not name.endswith(WAVEFORM_EXT + (".zip",)):
        raise RunError("VALIDATION_ERROR", "Format didukung: .mseed, .miniseed, .sac, atau .zip")
    upload_id = "up_" + secrets.token_hex(8)
    directory = upload_dir(org_id, upload_id)
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, name)
    size = 0
    try:
        with open(path, "wb") as out:
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise RunError("UPLOAD_TOO_LARGE", "Ukuran maksimal 200 MB")
                out.write(chunk)
        if name.endswith(".zip"):
            safe_extract(path, directory)
            os.remove(path)
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise
    return upload_id, directory


def read_csv_rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarise_upload(directory) -> dict:
    """Stations, channels, time span and station-hours of the waveform files; optional CSVs."""
    stations, files = {}, []
    extras = {"stations_csv": False, "picks_csv": False, "clusters_csv": False}
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        lower = name.lower()
        if lower == "stations.csv":
            extras["stations_csv"] = True
            continue
        if lower == "picks.csv":
            extras["picks_csv"] = True
            continue
        if lower == "clusters.csv":
            extras["clusters_csv"] = True
            continue
        if not lower.endswith(WAVEFORM_EXT):
            continue
        try:
            stream = read(path, headonly=True)
        except Exception as exc:
            raise RunError("VALIDATION_ERROR", f"{name} tidak dapat dibaca sebagai miniSEED/SAC: {str(exc)[:120]}")
        files.append(name)
        for trace in stream:
            if not trace.stats.channel.upper().startswith(CHANNEL_PREFIXES):
                continue
            key = f"{trace.stats.network}.{trace.stats.station}"
            entry = stations.setdefault(key, {"network": trace.stats.network, "code": trace.stats.station,
                                              "channels": set(), "start": trace.stats.starttime, "end": trace.stats.endtime})
            entry["channels"].add(trace.stats.channel)
            entry["start"] = min(entry["start"], trace.stats.starttime)
            entry["end"] = max(entry["end"], trace.stats.endtime)
    if not stations:
        raise RunError("VALIDATION_ERROR", "Tidak ada kanal BH*/HH*/SH* di file yang diunggah")
    start = min(s["start"] for s in stations.values())
    end = max(s["end"] for s in stations.values())
    seconds = end - start
    if seconds < MIN_SECONDS or seconds > MAX_SECONDS:
        raise RunError("VALIDATION_ERROR", "Durasi data harus antara 30 detik dan 24 jam")
    station_hours = sum((s["end"] - s["start"]) for s in stations.values()) / 3600
    return {
        "files": files,
        "stations": [{"network": s["network"], "code": s["code"], "channels": sorted(s["channels"]),
                      "start": str(s["start"]), "end": str(s["end"]),
                      "components": sorted({c[-1] for c in s["channels"]})} for s in stations.values()],
        "start": str(start),
        "end": str(end),
        "station_hours": round(station_hours, 4),
        **extras,
    }


def unknown_stations(db, org_id, summary, directory) -> list:
    """Upload stations that are neither in the visible catalog nor in an uploaded stations.csv."""
    listed = set()
    if summary.get("stations_csv"):
        for row in read_csv_rows(os.path.join(directory, "stations.csv")):
            listed.add((row.get("network", "").strip(), row.get("code", "").strip()))
    visible = {"$or": [{"owner_org_id": None}, {"owner_org_id": {"$exists": False}}, {"owner_org_id": org_id}]}
    missing = []
    for s in summary["stations"]:
        key = (s["network"], s["code"])
        if key in listed:
            continue
        if db.station.find_one({"network": key[0], "code": key[1], **visible}) is None:
            missing.append(f"{key[0]}.{key[1]}")
    return missing


def source_station_hours(source_type, inputs, upload=None) -> float:
    if source_type == "upload":
        return upload["summary"]["station_hours"]
    if source_type == "fdsn":
        seconds = UTCDateTime(inputs["end"]) - UTCDateTime(inputs["start"])
        if seconds < MIN_SECONDS or seconds > MAX_SECONDS:
            raise RunError("VALIDATION_ERROR", "Rentang waktu harus antara 30 detik dan 24 jam")
        return len(inputs["stations"]) * seconds / 3600
    if source_type == "snapshot":
        minutes = int(inputs.get("minutes", 0))
        if not 1 <= minutes <= MAX_SNAPSHOT_MINUTES:
            raise RunError("VALIDATION_ERROR", "Snapshot 1-60 menit")
        return len(inputs["stations"]) * minutes / 60
    raise RunError("VALIDATION_ERROR", "source_type harus upload, fdsn, atau snapshot")


def new_run_id():
    return "run_" + secrets.token_hex(8)
