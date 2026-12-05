"""Check which stations still deliver live data over SeedLink.

Runs inside the seedlink container (it has obspy, pymongo and the .env), no rebuild needed:

    docker compose exec -T seedlink python - < scripts/check_seedlink.py
    docker compose exec -T seedlink python - PS.JAY GE.PMG@geofon.gfz.de:18000 < scripts/check_seedlink.py

Without arguments it checks every station in the database (and counts the organizations that
enabled it); NET.STA[@host:port] arguments check candidates instead (default server EarthScope).
One INFO STREAMS request per server (EarthScope refuses many connections from one IP); a
station is LIVE when the newest sample of a vertical channel is at most MAX_AGE_SEC old.
"""
import os
import sys
from datetime import datetime, timezone

from lxml import etree
from obspy.clients.seedlink.basic_client import Client

MAX_AGE_SEC = 600
DEFAULT_SERVER = "rtserve.earthscope.org:18000"


def parse_time(text):
    text = (text or "").replace("T", " ").replace("Z", "").replace("/", "-")
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def server_streams(server):
    """{(net, sta): [(loc.cha, end_time)]} for the vertical channels a server holds."""
    host, _, port = server.partition(":")
    client = Client(host, int(port or 18000), timeout=60)
    try:
        client.get_info(level="channel")
    except TypeError:  # obspy fails filtering stations without streams; the raw INFO is still there
        pass
    xml = etree.fromstring(client._slclient.slconn.info_string.encode("utf-8"), etree.XMLParser(recover=True))
    streams = {}
    for station in xml.xpath("./station"):
        rows = streams.setdefault((station.attrib["network"], station.attrib["name"]), [])
        for stream in station.xpath("./stream"):
            if stream.attrib.get("seedname", "").endswith("Z"):
                rows.append((f"{stream.attrib.get('location', '')}.{stream.attrib['seedname']}", parse_time(stream.attrib.get("end_time"))))
    return streams


def verdict(rows):
    if rows is None:
        return "UNKNOWN", "server does not list this station"
    now = datetime.now(timezone.utc)
    timed = [(name, end) for name, end in rows if end]
    if not timed:
        return "NO DATA", "no vertical channel in the ring buffer"
    name, end = max(timed, key=lambda r: r[1])
    age = (now - end).total_seconds()
    return ("LIVE" if age <= MAX_AGE_SEC else "STALE"), f"{name} last sample {age:.0f} s ago"


def from_database():
    from pymongo import MongoClient

    host = os.getenv("database_host") or os.getenv("MONGO_HOST", "mongodb")
    port = int(os.getenv("database_port") or os.getenv("MONGO_PORT", 27017))
    db = MongoClient(host, port)[os.getenv("database_name") or os.getenv("MONGO_DB_NAME", "sispro-tews")]
    enabled = {}
    for link in db.org_stations.find({"enabled": True}):
        enabled[link["station_id"]] = enabled.get(link["station_id"], 0) + 1
    return [
        (s["network"], s["code"], s.get("server_seedlink") or DEFAULT_SERVER, enabled.get(s["_id"], 0))
        for s in db.station.find({}).sort([("network", 1), ("code", 1)])
    ]


def main():
    if sys.argv[1:]:
        stations = []
        for arg in sys.argv[1:]:
            code, _, server = arg.partition("@")
            net, _, sta = code.partition(".")
            stations.append((net, sta, server or DEFAULT_SERVER, None))
    else:
        stations = from_database()
    info = {}
    for server in sorted({s[2] for s in stations}):
        try:
            info[server] = server_streams(server)
        except Exception as error:  # unreachable server
            info[server] = error
    print(f"{'STATION':12} {'ORGS':>4}  {'STATUS':8} {'SERVER':30} DETAIL")
    live = 0
    for net, sta, server, orgs in stations:
        if isinstance(info[server], Exception):
            status, detail = "ERROR", f"server unreachable: {info[server]}"[:80]
        else:
            status, detail = verdict(info[server].get((net, sta)))
        live += status == "LIVE"
        print(f"{net + '.' + sta:12} {'-' if orgs is None else orgs:>4}  {status:8} {server:30} {detail}")
    print(f"\n{live}/{len(stations)} live (newest sample <= {MAX_AGE_SEC} s). ORGS = organizations that enabled the station (0 = not ingested).")


if __name__ == "__main__":
    main()
