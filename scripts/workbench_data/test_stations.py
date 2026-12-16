"""The import must never mix locations, channels or different providers."""
from stations import AUS, EARTH, candidates, passed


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
