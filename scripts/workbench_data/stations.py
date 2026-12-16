"""Recheck regional public SeedLink stations and produce opt-in CSV imports.

Run from the checkout with the existing ObsPy environment:
    python scripts/workbench_data/stations.py <fresh-directory>
another area or provider (south north west east; SeedLink host = FDSN base URL):
    python scripts/workbench_data/stations.py <fresh-directory> --bbox -48 -33 165 180 \
        --server link.geonet.org.nz=https://service.geonet.org.nz
or re-export a saved observation without network access:
    python scripts/workbench_data/stations.py <directory> --from-json observation.json

Only one streaming connection per provider. No database writes, subscriptions
to the application, billing changes or persistent waveform recordings.
"""
import argparse
import csv
import json
import math
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EARTH = "rtserve.earthscope.org"
AUS = "auspass.edu.au"
GFZ = "geofon.gfz.de"
SERVERS = {EARTH: "https://service.earthscope.org", AUS: "https://auspass.edu.au", GFZ: "https://geofon.gfz.de"}
BBOX = (-25, 25, 85, 160)  # south, north, west, east: Indonesia and its neighbours
FIELDS = "code name network channel location latitude longitude elevation server_seedlink server_fdsn".split()
REGIONS = {
    "parapat": "PS.PSI",
    "thailand-selatan": "TM.SKLT TM.SRIT TM.SURA",
    "kimberley": "AU.BMEBF AU.DERBY AU.KIM04 AU.KIM05 AU.KIM08 AU.KIM09 S1.AUBRM",
    "cairns": "AU.CN2S S1.AUCSH",
}
BANDS = ("BH", "HH", "SH")
MEASURES = ("packets", "samples", "first_end", "last_end", "hz", "varying_packets",
            "last_latency_s", "fresh_at_60s", "fresh_at_120s")


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def metadata(date, bbox=BBOX, errors=None):
    """Open stations inside `bbox` at every provider. A provider that fails is named in `errors`."""
    import requests

    stations = {}
    for host, url in SERVERS.items():
        query = dict(minlatitude=bbox[0], maxlatitude=bbox[1], minlongitude=bbox[2], maxlongitude=bbox[3],
                     format="text", level="station", starttime=date, endtime=utc(time.time())[:10], includerestricted="false")
        try:
            response = requests.get(url + "/fdsnws/station/1/query", params=query, timeout=75)
            if response.status_code == 400:  # GeoNet serves open data only and rejects the parameter
                del query["includerestricted"]
                response = requests.get(url + "/fdsnws/station/1/query", params=query, timeout=75)
            response.raise_for_status()
        except requests.RequestException as exc:
            if errors is not None:
                errors[host] = type(exc).__name__
            continue
        for row in csv.reader(response.text.splitlines(), delimiter="|"):
            if not row or row[0].startswith("#") or row[0] == "SY":
                continue
            net, code, lat, lon, height, name = row[:6]
            stations.setdefault(f"{net}.{code}", dict(network=net, code=code, name=name, latitude=lat,
                                                        longitude=lon, elevation=height))
    return stations


def active_codes(host, stations):
    from lxml import etree
    from obspy import UTCDateTime
    from obspy.clients.seedlink.basic_client import Client

    client = Client(host, 18000, timeout=180)  # a large provider's channel list takes over a minute on a slow link
    try:
        client.get_info(level="channel")
    except TypeError:
        # ObsPy 1.4 fails to filter stations without streams even with a valid INFO response.
        pass
    xml = client._slclient.slconn.info_string
    root = etree.fromstring(xml.encode(), etree.XMLParser(recover=True, resolve_entities=False))
    now = UTCDateTime()
    active = set()
    for site in root.findall("station"):
        key = site.get("network") + "." + site.get("name")
        if key not in stations:
            continue
        for ch in site.findall("stream"):
            if ch.get("type") != "D" or ch.get("seedname", "")[:2] not in (*BANDS, "EH"):
                continue
            try:
                age = now - UTCDateTime(ch.get("end_time", "").replace("/", "-"))
            except (ValueError, TypeError):
                continue
            if -3 <= age < 500:
                active.add(key)
                break
    return sorted(active)


def observe(stations, seconds):
    from obspy.clients.seedlink.easyseedlink import EasySeedLinkClient

    output, started, errors, selected = {}, {}, {}, {}
    lock = threading.Lock()
    for host in SERVERS:
        for attempt in (1, 2):  # a dropped INFO connection is usually gone on the second try
            try:
                codes = active_codes(host, stations)
                if codes:
                    selected[host] = codes
                errors.pop(host, None)
                break
            except Exception as exc:
                errors[host] = type(exc).__name__
                time.sleep(10)
    if not selected:
        raise RuntimeError(f"No active stations listed. Provider errors: {errors}")

    def collect(host, codes):
        client = EasySeedLinkClient(host + ":18000", autoconnect=False)
        client.conn.timeout = 55
        client.conn.set_net_timeout(55)

        def record(tr):
            stats = tr.stats
            # Some stations also send text LOG packets.
            if tr.data.dtype.kind not in "iuf" or not stats.npts:
                return
            if stats.network + "." + stats.station not in codes:
                return
            now, end = time.time(), stats.endtime.timestamp
            with lock:
                started.setdefault(host, now)
                row = output.setdefault(host, {}).setdefault(tr.id, [0, 0, end, end, stats.sampling_rate, 0, 0, 0, 0])
                row[0] += 1
                row[1] += stats.npts
                row[2] = min(row[2], end)
                row[3] = max(row[3], end)
                row[5] += int(tr.data.min() != tr.data.max())
                row[6] = round(now - end, 2)
                row[7] += int(-3 <= now - end <= 60)
                row[8] += int(-3 <= now - end <= 120)

        try:
            client.on_data = record
            client.connect()
            for key in codes:
                client.select_stream(*key.split("."), selector="???")
            client.run()
        except Exception as exc:
            with lock:
                errors[host] = type(exc).__name__

    # SeedLink negotiates station by station before the first packet: allow two seconds per station
    deadline = time.monotonic() + seconds + 90 + 2 * max(len(codes) for codes in selected.values())
    for host, codes in selected.items():
        threading.Thread(target=collect, args=(host, codes), daemon=True).start()
    while time.monotonic() < deadline:
        time.sleep(1)
        with lock:
            if all(host in errors or (host in started and time.time() - started[host] >= seconds)
                   for host in selected):
                break
    with lock:
        if not output:
            raise RuntimeError(f"No packets received. Provider errors: {errors}")
        return dict(finish=time.time(), starts=started.copy(), errors=errors.copy(), fields=MEASURES,
                    listed={host: len(codes) for host, codes in selected.items()},
                    metadata=stations, channels={h: {k: v[:] for k, v in rows.items()} for h, rows in output.items()})


def passed(values, finish):
    packets, _, first, last, _, varying, _, fresh, _ = values
    return packets >= 2 and last > first and varying >= 2 and fresh >= 2 and -3 <= finish - last <= 60


def candidates(observation):
    """An import requires one complete, fresh ZNE instrument at one provider."""
    groups = {}
    for host, channels in observation["channels"].items():
        for key, counts in channels.items():
            net, sta, loc, ch = key.split(".")
            if ch[:2] not in BANDS or ch[-1] not in "ZNE" or not passed(counts, observation["finish"]):
                continue
            groups.setdefault((net + "." + sta, host, loc, ch[:2]), {})[ch[-1]] = counts[4]
    selected = {}
    for (key, host, loc, band), rates in sorted(groups.items()):
        if set(rates) != set("ZNE") or len(set(rates.values())) != 1 or rates["Z"] < 20:
            continue
        if host not in SERVERS or key not in observation["metadata"] or key in selected:
            continue
        selected[key] = dict(**observation["metadata"][key], channel="|".join(band + c for c in "ENZ"),
                             location=loc, server_seedlink=host + ":18000", server_fdsn=SERVERS[host])
    return selected


def association_rule():
    """Association parameters of the default preset's tier (shared/tier-profiles.json)."""
    profiles = json.loads((ROOT / "shared/tier-profiles.json").read_text(encoding="utf-8"))
    tier = next(preset["tier"] for preset in profiles["presets"].values() if preset.get("default"))
    return profiles["params"]["association"][tier]


def km(a, b):
    """Great-circle distance, as ai/association/association_consumer.py distance_km."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def neighbours(stations, max_km):
    """{station: number of other stations within max_km}. Rows without coordinates are left out."""
    points = {}
    for key, row in stations.items():
        try:
            points[key] = (float(row["latitude"]), float(row["longitude"]))
        except (KeyError, TypeError, ValueError):
            continue
    return {key: sum(1 for other, q in points.items() if other != key and km(p, q) <= max_km)
            for key, p in points.items()}


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def export(observation, dest, baseline, top=0):
    dest.mkdir(parents=True, exist_ok=True)
    data = []
    finish = observation["finish"]
    for host, channels in sorted(observation["channels"].items()):
        for key, values in sorted(channels.items()):
            net, code, loc, ch = key.split(".")
            row = dict(zip(MEASURES, values))
            row.update(server=host, network=net, code=code, location=loc, channel=ch, observed_utc=utc(finish),
                       age_s=round(finish - row["last_end"], 2), first_end=utc(row["first_end"]),
                       last_end=utc(row["last_end"]), passed=passed(values, finish))
            data.append(row)
    write_csv(dest / "kanal-seedlink.csv",
              ["server", "network", "code", "location", "channel", *MEASURES, "observed_utc", "age_s", "passed"], data)
    with baseline.open(encoding="utf-8-sig") as f:
        existing = {s["network"] + "." + s["code"] for s in csv.DictReader(f)}
    eligible = candidates(observation)
    sets = {name: codes.split() for name, codes in REGIONS.items()}
    sets["demo"] = [k for name, group in sets.items() if name != "cairns" for k in group]
    sets["semua"] = sorted(eligible)
    # A station can join an association only with min_stations - 1 others inside the rule's distance.
    rule = association_rule()
    near = neighbours(eligible, rule["max_distance_km"])
    ranked = sorted(near, key=lambda k: (-near[k], k))
    write_csv(dest / "kelompok-asosiasi.csv",
              ["network", "code", "latitude", "longitude", "server_seedlink", "neighbours", "monitored"],
              [dict(network=eligible[k]["network"], code=eligible[k]["code"], latitude=eligible[k]["latitude"],
                    longitude=eligible[k]["longitude"], server_seedlink=eligible[k]["server_seedlink"],
                    neighbours=near[k], monitored=k in existing) for k in ranked])
    # shortcut: neighbours are counted among all eligible stations, not only the ones imported with
    # --top; count inside the chosen set if small batches from scattered areas are ever needed
    dense = [k for k in ranked if k not in existing and near[k] >= rule["min_stations"] - 1]
    sets["padat"] = dense[:top] if top else dense
    for name, codes in sets.items():
        rows = [eligible[k] for k in codes if k in eligible and k not in existing]
        write_csv(dest / f"impor-{name}.csv", FIELDS, rows)
        print(name, len(rows))
    print("Unique packet channels:", len(set().union(*observation["channels"].values())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--from-json", type=Path)
    parser.add_argument("--baseline", type=Path, default=ROOT / "services/api/data/station_public20.csv")
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--bbox", type=float, nargs=4, default=BBOX, metavar=("SOUTH", "NORTH", "WEST", "EAST"))
    parser.add_argument("--server", action="append", default=[], metavar="SEEDLINK_HOST=FDSN_URL",
                        help="extra provider, e.g. link.geonet.org.nz=https://service.geonet.org.nz")
    parser.add_argument("--top", type=int, default=0, help="keep only the N densest rows in impor-padat.csv")
    args = parser.parse_args()
    for entry in args.server:
        host, _, url = entry.partition("=")
        if not host or not url.startswith("http"):
            parser.error("--server expects SEEDLINK_HOST=FDSN_URL")
        SERVERS[host] = url.rstrip("/")
    if args.from_json:
        observation = json.loads(args.from_json.read_text(encoding="utf-8-sig"))
    else:
        date = utc(time.time() - 86400)[:10]
        errors = {}
        observation = observe(metadata(date, args.bbox, errors), max(30, args.seconds))
        observation["errors"] = {**errors, **observation["errors"]}
        observation["bbox"] = list(args.bbox)
        args.dest.mkdir(parents=True, exist_ok=True)
        (args.dest / "observation.json").write_text(json.dumps(observation, indent=2), encoding="utf-8")
    export(observation, args.dest, args.baseline, args.top)


if __name__ == "__main__":
    main()
