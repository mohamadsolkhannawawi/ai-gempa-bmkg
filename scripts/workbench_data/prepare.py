"""Prepare real Palu Workbench uploads outside Git using the versioned GE recordings.

From the repository root, run with the existing Python environment:
    python scripts/workbench_data/prepare.py ../bahan-workbench

The first run also fetches GEOFON QuakeML. Keep that file for offline rebuilds.
Waveform attribution: GEOFON Data Centre (1993), doi:10.14470/TR560404,
and the BMKG-operated IA network. Pick attribution: GEOFON / GEVN, gfz2018tabt.
"""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import requests
from obspy import Stream, UTCDateTime, read, read_events

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples"
EVENT = "gfz2018tabt"
QUAKEML = f"https://geofon.gfz.de/fdsnws/event/1/query?eventid={EVENT}&includearrivals=true"


def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise FileExistsError(f"{path} differs. Choose a fresh destination.")
    else:
        path.write_bytes(data)


def sample(name):
    data = (SAMPLES / name).read_bytes()
    manifest = json.loads((SAMPLES / "manifest.json").read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != manifest["files"][name]["sha256"]:
        raise ValueError(f"Unexpected checksum for {name}")
    return data


def catalogue(path, stream):
    if not path.exists():
        response = requests.get(QUAKEML, timeout=60)
        response.raise_for_status()
        data = response.content
    else:
        data = path.read_bytes()
    event = read_events(io.BytesIO(data), format="QUAKEML")[0]
    if event.resource_id.id.split("/")[-1] != EVENT:
        raise ValueError("Wrong GEOFON event")
    vertical = {tr.id: tr for tr in stream.select(component="Z")}
    rows = []
    for arrival in event.preferred_origin().arrivals:
        pick = arrival.pick_id.get_referred_object()
        if not pick or pick.waveform_id.id not in vertical or arrival.phase != "P" or not arrival.time_weight:
            continue
        trace = vertical[pick.waveform_id.id]
        if not (trace.stats.starttime < pick.time < trace.stats.endtime):
            raise ValueError(f"Pick outside {trace.id}")
        rows.append((trace.stats.network, trace.stats.station, arrival.phase, str(pick.time), pick.evaluation_mode))
    if len(rows) != len(vertical) or len({row[:2] for row in rows}) != 5:
        raise ValueError("Expected one preferred-origin P arrival per GE station")
    save(path, data)
    return sorted(rows, key=lambda row: row[3])


def as_csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode()


def packed(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, data in entries.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def prepare(output):
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Choose a destination outside the checkout")
    uploads = output / "unggahan"
    uploads.mkdir(parents=True, exist_ok=True)
    mseed_zip = sample("palu-2018-mseed.zip")
    sac_zip = sample("palu-2018-sac.zip")
    with zipfile.ZipFile(io.BytesIO(mseed_zip)) as archive:
        wave = archive.read("palu-2018.mseed")
        stations = archive.read("stations.csv")
    with zipfile.ZipFile(io.BytesIO(sac_zip)) as archive:
        sac = archive.read("GE.TOLI2..BHZ.sac")
    stream = read(io.BytesIO(wave), format="MSEED")
    rows = catalogue(output / "geofon-palu.xml", stream)
    header = ["network", "station", "phase", "time_utc"]
    picks = as_csv(header, [row[:4] for row in rows])
    clusters = as_csv(["cluster_id", *header], [[EVENT, *row[:4]] for row in rows])
    save(output / "referensi-pick-geofon.csv", as_csv([*header, "evaluation_mode"], rows))
    base = {"palu-2018.mseed": wave, "stations.csv": stations}

    # Preserve each station's sampling grid and integer amplitudes. No padding or retiming.
    chosen = {row[:2] for row in rows[:3]}
    short = Stream([tr for tr in stream if (tr.stats.network, tr.stats.station) in chosen])
    start = UTCDateTime("2018-09-28T10:02:45Z")
    short.trim(start, start + 90, nearest_sample=False)
    buf = io.BytesIO()
    short.write(buf, format="MSEED", encoding="STEIM2", reclen=512)
    mini = buf.getvalue()
    columns, *metadata = csv.reader(io.StringIO(stations.decode()))
    reduced = as_csv(columns, [row for row in metadata if tuple(row[:2]) in chosen])
    files = {
        "01-palu-5-stasiun-mseed.zip": mseed_zip,
        "02-palu-picks-geofon.zip": packed({**base, "picks.csv": picks}),
        "03-palu-clusters-geofon.zip": packed({**base, "picks.csv": picks, "clusters.csv": clusters}),
        "04-palu-5-stasiun-sac.zip": sac_zip,
        "05-palu-5-stasiun.mseed": wave,
        "06-palu-3-stasiun.miniseed": mini,
        "07-palu-GE.TOLI2.BHZ.sac": sac,
        "08-palu-3-stasiun-90s.zip": packed({"palu.miniseed": mini, "stations.csv": reduced}),
    }
    for name, data in files.items():
        save(uploads / name, data)
        print(f"{name}  {len(data)} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    prepare(parser.parse_args().output.resolve())
