import pytest

from conftest import FakeConsumer, load_worker

WORKERS = [
    ("p-pick/consumer/pick_consumer.py", "seisra-p-pick-consumer"),
    ("phase-arrival/phase-arrival_consumer.py", "seisra-phase-arrival"),
    ("association/association_consumer.py", "seisra-association"),
    ("locmag/locmag_consumer.py", "seisra-locmag"),
]


@pytest.mark.parametrize("path,group", WORKERS)
def test_every_worker_consumes_in_its_own_group(path, group):
    FakeConsumer.created.clear()
    load_worker(path, "groups_" + path.split("/")[0].replace("-", "_"))
    assert [kwargs.get("group_id") for _, kwargs in FakeConsumer.created] == [group]
