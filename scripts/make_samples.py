"""Build the sample data package in samples/ (PRD D12, docs/PLAN_RILIS.md §6).

Downloads real waveforms from public FDSN servers, so every file can be rebuilt:

    python scripts/make_samples.py            # needs obspy and internet access

Writes samples/manifest.json with the source, time window, stations and sha256 of each file.
Waveforms are resampled to 20 Hz (what the pipeline uses) and stored as Steim2 integers to
keep the package small enough to commit.
"""
import csv
import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from obspy import Stream, UTCDateTime
from obspy.clients.fdsn import Client
from obspy.geodetics import locations2degrees
from obspy.taup import TauPyModel

OUT = Path(__file__).resolve().parents[1] / "samples"
RATE = 20.0
PALU_EVENT_ID = "us1000h3p4"  # USGS: Mw 7.5 Palu, Sulawesi, 2018-09-28
# The regional event is chosen once (largest M >= 6 in Banda/Maluku in this window) and then frozen
REGIONAL = dict(minlatitude=-10, maxlatitude=3, minlongitude=120, maxlongitude=135, minmagnitude=6.0,
                starttime=UTCDateTime("2024-01-01"), endtime=UTCDateTime("2025-06-30"))
# Live stations of station_public20.csv served by EarthScope (location code where a station has two sensors)
LIVE = [("II", "KAPI", "00"), ("IU", "DAV", "00"), ("II", "COCO", "00"), ("PS", "JAY", ""), ("PS", "KOR", ""),
        ("MY", "KOM", ""), ("MY", "IPM", ""), ("MS", "BESC", ""), ("AU", "DPH", ""), ("AU", "KDU", "")]
manifest = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "files": {}}


def to_pipeline_rate(stream: Stream) -> Stream:
    stream.merge(method=1, fill_value="interpolate")
    for tr in stream:
        tr.detrend("demean")
        if tr.stats.sampling_rate != RATE:
            tr.filter("lowpass", freq=RATE * 0.4, zerophase=True)
            tr.resample(RATE)
        tr.data = np.round(tr.data).astype(np.int32)
    return stream


def mseed_bytes(stream: Stream) -> bytes:
    buffer = io.BytesIO()
    stream.write(buffer, format="MSEED", encoding="STEIM2", reclen=512)
    return buffer.getvalue()


def save(name: str, data: bytes, **meta):
    (OUT / name).write_bytes(data)
    manifest["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), **meta}
    print(f"{name:32s} {len(data) / 1024:8.1f} KB")


def zipped(entries: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return buffer.getvalue()


def stations_csv(inventory) -> str:
    """Columns the Workbench reads from stations.csv (services/runner/runner.py)."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["network", "code", "name", "latitude", "longitude", "elevation"])
    for net in inventory:
        for sta in net:
            writer.writerow([net.code, sta.code, sta.site.name or sta.code, sta.latitude, sta.longitude, sta.elevation])
    return out.getvalue()


def three_component(stream: Stream) -> Stream:
    keep = Stream()
    for station in {tr.stats.station for tr in stream}:
        part = stream.select(station=station)
        if {tr.stats.channel[-1] for tr in part} >= {"Z", "N", "E"}:
            keep += part
    return keep


def nearest_stations(client, origin, network, channel, radius, count, **kwargs):
    inventory = client.get_stations(network=network, channel=channel, latitude=origin.latitude,
                                    longitude=origin.longitude, maxradius=radius, starttime=origin.time,
                                    endtime=origin.time + 600, level="channel", **kwargs)
    stations = sorted(((locations2degrees(origin.latitude, origin.longitude, s.latitude, s.longitude), n.code, s.code)
                       for n in inventory for s in n), key=lambda x: x[0])
    return inventory, stations[:count]


def picks_and_clusters(inventory, origin, stream: Stream):
    """Theoretical iasp91 P/S times (flow E samples), only for stations present in `stream`."""
    model = TauPyModel("iasp91")
    present = {(tr.stats.network, tr.stats.station) for tr in stream}
    picks, clusters = ["network,station,phase,time_utc,uncertainty_s"], ["cluster_id,network,station,phase,time_utc"]
    for net in inventory:
        for sta in net:
            if (net.code, sta.code) not in present:
                continue
            distance = locations2degrees(origin.latitude, origin.longitude, sta.latitude, sta.longitude)
            for phase in ("P", "S"):
                arrivals = model.get_travel_times(origin.depth / 1000, distance, phase_list=[phase, phase.lower()])
                if arrivals:
                    when = (origin.time + arrivals[0].time).isoformat() + "Z"
                    picks.append(f"{net.code},{sta.code},{phase},{when},0.5")
                    clusters.append(f"1,{net.code},{sta.code},{phase},{when}")
    return "\n".join(picks) + "\n", "\n".join(clusters) + "\n"


def main():
    OUT.mkdir(exist_ok=True)
    usgs, geofon, earthscope = Client("USGS"), Client("GFZ"), Client("https://service.earthscope.org")

    # ---- Palu 2018 (GEOFON GE stations nearest the epicentre)
    event = usgs.get_events(eventid=PALU_EVENT_ID)[0]
    origin = event.preferred_origin() or event.origins[0]
    inventory, nearest = nearest_stations(geofon, origin, "GE", "BH?", 8, 8)
    bulk = [(n, s, "*", "BH?", origin.time - 60, origin.time + 300) for _, n, s in nearest]
    palu = to_pipeline_rate(three_component(geofon.get_waveforms_bulk(bulk)))
    palu_inv = inventory
    codes = sorted({f"{tr.stats.network}.{tr.stats.station}" for tr in palu})
    event_meta = {"event": PALU_EVENT_ID, "origin": str(origin.time), "lat": origin.latitude, "lon": origin.longitude,
                  "depth_km": origin.depth / 1000, "magnitude": event.preferred_magnitude().mag, "server": "GEOFON (GFZ)",
                  "window": "origin -60 s .. +300 s", "stations": codes}
    st_csv = stations_csv(palu_inv)
    save("palu-2018-mseed.zip", zipped({"palu-2018.mseed": mseed_bytes(palu), "stations.csv": st_csv}), **event_meta)

    sac_entries = {"stations.csv": st_csv}
    for tr in palu:
        coords = palu_inv.get_coordinates(tr.id, tr.stats.starttime)
        tr.stats.sac = {"stla": coords["latitude"], "stlo": coords["longitude"], "stel": coords["elevation"],
                        "evla": origin.latitude, "evlo": origin.longitude, "evdp": origin.depth / 1000}
        buffer = io.BytesIO()
        tr.write(buffer, format="SAC")
        sac_entries[f"{tr.id}.sac"] = buffer.getvalue()
    save("palu-2018-sac.zip", zipped(sac_entries), **event_meta)

    first = codes[0].split(".")[1]
    single = palu.select(station=first)
    save("single-station.mseed", mseed_bytes(single), **{**event_meta, "stations": [codes[0]], "expect": "association/locmag: min_stations"})
    save("vertical-only.mseed", mseed_bytes(palu.select(component="Z")),
         **{**event_meta, "expect": "phase_arrival: S not computed (no_horizontal)"})

    picks, clusters = picks_and_clusters(palu_inv, origin, palu)
    save("picks.csv", picks.encode(), source="iasp91 travel times for palu-2018 stations", event=PALU_EVENT_ID)
    save("clusters.csv", clusters.encode(), source="iasp91 travel times for palu-2018 stations", event=PALU_EVENT_ID)

    quiet = origin.time - 86400 * 8  # a week before the sequence
    noise = to_pipeline_rate(geofon.get_waveforms(single[0].stats.network, first, "*", "BH?", quiet, quiet + 300))
    save("noise-only.mseed", mseed_bytes(noise), server="GEOFON (GFZ)", window=f"{quiet} +300 s", stations=[codes[0]],
         expect="no event; run explains why stages are empty")

    # ---- Regional event recorded by the live stations
    regional = usgs.get_events(orderby="magnitude", limit=1, **REGIONAL)[0]
    r_origin = regional.preferred_origin() or regional.origins[0]
    r_stream, r_inv = Stream(), None
    for net, sta, loc in LIVE:
        try:
            inv = earthscope.get_stations(network=net, station=sta, location=loc or "*", channel="BH?",
                                          starttime=r_origin.time, endtime=r_origin.time + 600, level="channel")
            r_stream += earthscope.get_waveforms(net, sta, loc or "*", "BH?", r_origin.time - 60, r_origin.time + 540)
            r_inv = inv if r_inv is None else r_inv + inv
        except Exception as err:  # a station without data in this window is skipped, not fatal
            print(f"skip {net}.{sta}: {str(err)[:80]}")
    r_stream = to_pipeline_rate(three_component(r_stream))
    save("regional-live-stations.zip",
         zipped({"regional.mseed": mseed_bytes(r_stream), "stations.csv": stations_csv(r_inv)}),
         event=re.search(r"eventid=([^&]+)", regional.resource_id.id).group(1), origin=str(r_origin.time), lat=r_origin.latitude,
         lon=r_origin.longitude, depth_km=r_origin.depth / 1000, magnitude=regional.preferred_magnitude().mag,
         server="EarthScope", window="origin -60 s .. +540 s",
         stations=sorted({f"{tr.stats.network}.{tr.stats.station}" for tr in r_stream}))

    # ---- Station import samples (/config/station)
    import_rows = ["code,name,network,channel,location,latitude,longitude,elevation,server_seedlink,server_fdsn"]
    for net in palu_inv:
        for sta in list(net)[:3]:
            import_rows.append(f"{sta.code},\"{sta.site.name or sta.code}\",{net.code},BHZ|BHN|BHE,,"
                               f"{sta.latitude},{sta.longitude},{sta.elevation},geofon.gfz.de:18000,https://geofon.gfz.de")
    save("stations-import.csv", ("\n".join(import_rows) + "\n").encode(), source="GEOFON station metadata")
    xml = io.BytesIO()
    geofon.get_stations(network="GE", station=",".join(c.split(".")[1] for c in codes[:2]), level="channel",
                        channel="BH?", starttime=origin.time).write(xml, format="STATIONXML")
    save("stations.xml", xml.getvalue(), source="GEOFON fdsnws-station level=channel", stations=codes[:2])

    # ---- Invalid uploads (validation and security tests)
    save("invalid.zip", zipped({"broken.mseed": b"this is not miniSEED\n" * 20}), expect="400: file cannot be read")
    traversal = io.BytesIO()
    with zipfile.ZipFile(traversal, "w") as z:
        z.writestr(zipfile.ZipInfo("../../evil.mseed"), mseed_bytes(single.slice(single[0].stats.starttime, single[0].stats.starttime + 10)))
    save("traversal.zip", traversal.getvalue(), expect="400: path traversal rejected")

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"total {sum(f['bytes'] for f in manifest['files'].values()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
