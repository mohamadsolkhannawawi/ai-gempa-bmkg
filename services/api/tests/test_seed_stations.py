import seed_ia_stations
from conftest import db

HEADER = "code,name,network,channel,longitude,latitude,elevation,location,server_seedlink,server_fdsn\n"


def write_csv(tmp_path, *codes):
    path = tmp_path / "stations.csv"
    rows = "".join(f'{c},{c},IA,"[\'BHZ\']",110,-7,10,,host:18000,\n' for c in codes)
    path.write_text(HEADER + rows, encoding="utf-8")
    return str(path)


def test_seed_keeps_stations_added_through_the_api(tmp_path, monkeypatch):
    db.station.insert_one({"code": "MANUAL", "network": "XX", "name": "Ditambah lewat API"})
    monkeypatch.setattr(seed_ia_stations, "CSV_PATH", write_csv(tmp_path, "AAA", "BBB"))
    seed_ia_stations.import_stations()

    monkeypatch.setattr(seed_ia_stations, "CSV_PATH", write_csv(tmp_path, "BBB"))
    seed_ia_stations.import_stations()

    assert sorted(s["code"] for s in db.station.find()) == ["BBB", "MANUAL"]
