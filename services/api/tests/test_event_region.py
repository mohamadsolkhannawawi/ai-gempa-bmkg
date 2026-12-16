from repositories.event_repository import fill_region


def test_region_for_locator():
    event = dict(longitude=-69, latitude=-22)
    fill_region(event)
    assert event["region"] == "NORTHERN CHILE"
    for fields in [{"region": "Manual"}, {"latitude": 91}, {"longitude": None}, {"latitude": "nan"}]:
        record = dict(event, **fields)
        if "region" not in fields:
            record.pop("region")
        original = record.copy()
        fill_region(record)
        assert record == original
