"""The import must never mix locations, channels or different providers."""
import requests

import stations
from stations import AUS, EARTH, candidates, metadata, neighbours, passed


def packets(**changes):
    row = dict(total=4, samples=1200, first=50, last=95, hz=40, varying=3, delay=3, fresh=3, recent=4)
    row.update(changes)
    return list(row.values())


def test_fresh_dynamic_samples_are_required():
    assert passed(packets(), 100)
    for change in [dict(varying=0), dict(fresh=1), dict(first=95), dict(last=120), dict(total=1)]:
        assert not passed(packets(**change), 100)
    assert not passed(packets(), 160)


def test_do_not_mix_components_from_different_sensors():
    channels = {"AU.TEST.00.BHZ": packets(), "AU.TEST.00.BHN": packets(),
                "AU.TEST.10.BHE": packets(), "AU.TEST.00.HHE": packets()}
    obs = {"finish": 100, "metadata": {"AU.TEST": {"network": "AU", "code": "TEST"}},
           "channels": {EARTH: channels, AUS: {"AU.TEST.00.BHE": packets()}}}
    assert not candidates(obs)
    for p in [packets(hz=20), packets(varying=0), packets(first=95)]:
        channels["AU.TEST.00.BHE"] = p
        assert not candidates(obs)
    channels["AU.TEST.00.BHE"] = packets()
    row = candidates(obs)["AU.TEST"]
    assert row["location"] == "00" and row["channel"] == "BHE|BHN|BHZ"
    assert row["server_seedlink"] == EARTH + ":18000"


class Reply:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def test_one_failing_provider_does_not_stop_the_survey(monkeypatch):
    calls = []

    def get(url, params, timeout):
        calls.append((url, dict(params)))
        if "down" in url:
            raise requests.ConnectionError("unreachable")
        if "strict" in url and "includerestricted" in params:
            return Reply(400)  # GeoNet: "exclude restricted is not supported"
        return Reply(200, "#Network|Station|Latitude|Longitude|Elevation|SiteName\nNZ|WEL|-41.28|174.77|138|Wellington\n")

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(stations, "SERVERS", {"down.example": "https://down.example", "strict.example": "https://strict.example"})
    errors = {}
    found = metadata("2026-12-15", (-48, -33, 165, 180), errors)
    assert errors == {"down.example": "ConnectionError"}
    assert found == {"NZ.WEL": dict(network="NZ", code="WEL", name="Wellington", latitude="-41.28", longitude="174.77", elevation="138")}
    box = calls[1][1]
    assert (box["minlatitude"], box["maxlatitude"], box["minlongitude"], box["maxlongitude"]) == (-48, -33, 165, 180)
    assert "includerestricted" not in calls[-1][1]


def test_neighbours_count_stations_inside_the_rule_distance():
    # one degree of longitude at the equator is 111 km
    rows = {name: dict(latitude="0", longitude=str(lon)) for name, lon in
            [("A", 100), ("B", 102), ("C", 104), ("FAR", 120)]}
    rows["NOWHERE"] = dict(latitude="", longitude=None)
    assert neighbours(rows, 500) == {"A": 2, "B": 2, "C": 2, "FAR": 0}
    assert neighbours(rows, 300) == {"A": 1, "B": 2, "C": 1, "FAR": 0}


def test_dense_import_follows_the_association_rule(tmp_path):
    rule = stations.association_rule()
    assert rule["algorithm"] == "time_window" and rule["min_stations"] >= 2
    channels = {}
    meta = {}
    for name, lon in [("AAA", 100), ("BBB", 101), ("CCC", 102), ("LONE", 140)]:
        meta[f"XX.{name}"] = dict(network="XX", code=name, name=name, latitude="0", longitude=str(lon), elevation="0")
        channels.update({f"XX.{name}..HH{c}": packets() for c in "ZNE"})
    obs = {"finish": 100, "metadata": meta, "channels": {EARTH: channels}}
    baseline = tmp_path / "baseline.csv"
    baseline.write_text("network,code\nXX,AAA\n", encoding="utf-8")
    stations.export(obs, tmp_path, baseline, top=1)
    ranked = (tmp_path / "kelompok-asosiasi.csv").read_text(encoding="utf-8").splitlines()
    assert ranked[0] == "network,code,latitude,longitude,server_seedlink,neighbours,monitored"
    assert ranked[-1].startswith("XX,LONE,") and ranked[-1].endswith(",0,False")
    dense = (tmp_path / "impor-padat.csv").read_text(encoding="utf-8").splitlines()
    assert len(dense) == 2 and dense[1].startswith("BBB,")      # top=1; AAA is monitored already, LONE has no neighbour
