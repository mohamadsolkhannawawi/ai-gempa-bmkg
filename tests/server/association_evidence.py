"""Evidence that live associations follow the rule of their tier (runs in the api container, read only).

    docker compose exec -T api python3 - [hours] < tests/server/association_evidence.py

For every live cluster of the last `hours` (default 24): the first pick of each station, its delay
after the earliest pick and its distance from that pick's station, next to the tier's
`window_sec`, `max_distance_km` and `min_stations` (shared/tier-profiles.json). The verdict is
given for the `time_window` algorithm only; travel-time tiers group by origin time at a source
point, so their rows are measurements. Prints Markdown, then the newest cluster as a Workbench
`picks.csv` (network,station,phase,time_utc).
"""
import math
import sys


def km(a, b):
    """Great-circle distance, as ai/association/association_consumer.py distance_km."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def measure(picks, rule):
    """picks: [{"station", "time", "lat", "lon"}]; a deleted pick or station has None values.

    The worker anchors a group at its earliest pick and keeps the first pick per station
    (time_window in association_consumer.py), so the same is measured here."""
    known = [p for p in picks if p.get("time") is not None and p.get("station")]
    first = {}
    for p in sorted(known, key=lambda p: p["time"]):
        first.setdefault(p["station"], p)
    rows = list(first.values())
    if not rows:
        return {"stations": 0, "complete": False, "rows": []}
    anchor = rows[0]
    located = lambda p: p.get("lat") is not None and p.get("lon") is not None  # noqa: E731
    out = []
    for p in rows:
        row = {"station": p["station"], "time": p["time"], "delay_s": round((p["time"] - anchor["time"]).total_seconds(), 2)}
        if located(p) and located(anchor):
            row["distance_km"] = round(km((anchor["lat"], anchor["lon"]), (p["lat"], p["lon"])), 2)
        out.append(row)
    complete = len(known) == len(picks) and all(located(p) for p in rows)
    result = {"stations": len(rows), "span_s": out[-1]["delay_s"], "complete": complete, "rows": out}
    distances = [r["distance_km"] for r in out if "distance_km" in r]
    if distances:
        result["max_distance_km"] = max(distances)
    if complete and rule.get("algorithm") == "time_window":
        result["meets_rule"] = (result["stations"] >= rule["min_stations"] and result["span_s"] <= rule["window_sec"]
                                and result["max_distance_km"] <= rule["max_distance_km"])
    return result


def main(hours):
    from datetime import datetime, timedelta

    sys.path.insert(0, "/app")
    from configuration.database import get_db
    from services.pricing_service import profiles

    db = get_db()
    since = datetime.utcnow() - timedelta(hours=hours)
    rules = profiles()["params"]["association"]
    clusters = list(db.cluster.find({"source": {"$ne": "sandbox"}, "created_at": {"$gte": since}}).sort("created_at", 1))
    print(f"Asosiasi live sejak {since:%Y-%m-%d %H:%M} UTC ({hours} jam): {len(clusters)} kelompok\n")
    newest = None
    for cluster in clusters:
        docs = {p["_id"]: p for p in db.pick.find({"_id": {"$in": cluster.get("pick_ids", [])}})}
        stations = {s["_id"]: s for s in db.station.find({"_id": {"$in": [p.get("station_id") for p in docs.values()]}})}
        picks = []
        for pick_id in cluster.get("pick_ids", []):
            doc = docs.get(pick_id) or {}
            station = stations.get(doc.get("station_id")) or {}
            picks.append({"station": f"{station['network']}.{station['code']}" if station else None,
                          "time": doc.get("timestamp"), "lat": station.get("latitude"), "lon": station.get("longitude")})
        tier = (cluster.get("execution_meta") or {}).get("tiers", {}).get("association")
        rule = rules.get(tier, {})
        result = measure(picks, rule)
        verdict = {True: "SESUAI aturan", False: "TIDAK sesuai aturan"}.get(
            result.get("meets_rule"), "data tidak lengkap" if not result["complete"] else "hanya pengukuran")
        print(f"### {cluster['_id']} · dibuat {cluster['created_at']:%Y-%m-%d %H:%M:%S} UTC · tier {tier} "
              f"({rule.get('algorithm')}) · {verdict}")
        if "window_sec" in rule:
            print(f"Aturan: ≥ {rule['min_stations']} stasiun, ≤ {rule['window_sec']} s, ≤ {rule['max_distance_km']} km. "
                  f"Terukur: {result['stations']} stasiun, {result.get('span_s', '–')} s, "
                  f"{result.get('max_distance_km', '–')} km.\n")
        print("| Stasiun | Waktu pick UTC | Selisih (s) | Jarak dari stasiun pertama (km) |\n|---|---|---:|---:|")
        for row in result["rows"]:
            print(f"| {row['station']} | {row['time']:%H:%M:%S.%f} | {row['delay_s']} | {row.get('distance_km', '–')} |")
        print()
        if result["rows"]:
            newest = result
    if newest:
        print("picks.csv kelompok terbaru (unggah bersama rekamannya di Workbench):\n\nnetwork,station,phase,time_utc")
        for row in newest["rows"]:
            network, code = row["station"].split(".", 1)
            print(f"{network},{code},P,{row['time']:%Y-%m-%dT%H:%M:%S.%f}Z")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
