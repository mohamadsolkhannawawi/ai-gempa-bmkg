"""Recheck regional public SeedLink stations and produce opt-in CSV imports.

Run from the checkout with the existing ObsPy environment:
    python scripts/workbench_data/stations.py <fresh-directory>
or re-export a saved observation without network access:
    python scripts/workbench_data/stations.py <directory> --from-json observation.json

Only one streaming connection per provider. No database writes, subscriptions
to the application, billing changes or persistent waveform recordings.
"""
import argparse
import csv
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EARTH = "rtserve.earthscope.org"
AUS = "auspass.edu.au"
GFZ = "geofon.gfz.de"
SERVERS = {EARTH: "https://service.earthscope.org", AUS: "https://auspass.edu.au", GFZ: "https://geofon.gfz.de"}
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


def metadata(date):
    import requests

    stations = {}
    for url in SERVERS.values():
        query = dict(minlatitude=-18, maxlatitude=12, minlongitude=90, maxlongitude=146,
                     format="text", level="station", starttime=date, endtime=utc(time.time())[:10], includerestricted="false")
        response = requests.get(url + "/fdsnws/station/1/query", params=query, timeout=75)
        response.raise_for_status()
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

    client = Client(host, 18000, timeout=65)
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
        try:
            codes = active_codes(host, stations)
            if codes:
                selected[host] = codes
        except Exception as exc:
            errors[host] = type(exc).__name__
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

    deadline = time.monotonic() + seconds + 90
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


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def export(observation, dest, baseline):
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
    args = parser.parse_args()
    if args.from_json:
        observation = json.loads(args.from_json.read_text(encoding="utf-8-sig"))
    else:
        date = utc(time.time() - 86400)[:10]
        observation = observe(metadata(date), max(30, args.seconds))
        args.dest.mkdir(parents=True, exist_ok=True)
        (args.dest / "observation.json").write_text(json.dumps(observation, indent=2), encoding="utf-8")
    export(observation, args.dest, args.baseline)


if __name__ == "__main__":
    main()
