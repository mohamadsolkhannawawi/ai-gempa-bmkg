"""Offline checks for worker lifecycle and both delivery paths."""
import json
import sys
import time
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pytest
from obspy import Trace, UTCDateTime

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import seedlink_scheduler_roy as ingest

STATION = {"network": "AU", "code": "DRS", "channel": ["BHZ"], "server_seedlink": "local"}


def test_reconnect_after_close_and_constructor_error():
    first, second = Mock(), Mock()
    first.close.side_effect = OSError()
    with patch.object(ingest, "MySeedLinkClient", side_effect=[first, ConnectionError(), second]), \
            patch.object(ingest.time, "sleep", side_effect=[None, None, KeyboardInterrupt]) as pause:
        with pytest.raises(KeyboardInterrupt):
            ingest.batch_run_client("local", [STATION], Mock())
    for client in [first, second]:
        client.start.assert_called_once()
        client.close.assert_called_once()
    assert pause.call_count == 3


def test_watchdog_requires_recent_full_delivery():
    assert not ingest.stalled(200, 100, 0)
    assert ingest.stalled(280, 100, 0)
    assert not ingest.stalled(280, 100, 270)


def test_replica_sharding_works_for_reordered_results_and_multiple_servers():
    rows = [dict(STATION, code=str(i), server_seedlink=str(i % 2)) for i in range(9)]
    groups = [[s["code"] for _, batch in ingest.packets_by_server(seq, i, 2) for s in batch]
              for seq, i in [(rows, "1"), (reversed(rows), "2")]]
    assert sorted(sum(groups, [])) == [str(i) for i in range(9)]


@pytest.mark.parametrize("failure", [None, "kafka", "redis", "stale", "expired", "future"])
def test_delivery_ack_and_endtime(tmp_path, monkeypatch, failure):
    marker = tmp_path / "heartbeat"
    raw, display, broker = Mock(), Mock(), Mock()
    monkeypatch.setattr(ingest, "HEARTBEAT", marker)
    monkeypatch.setattr(ingest, "store_redis_message", raw)
    monkeypatch.setattr(ingest, "publish_redis_message", display)
    if failure == "kafka":
        broker.send.return_value.get.side_effect = TimeoutError()
    if failure == "redis":
        display.side_effect = TimeoutError()
    client = ingest.MySeedLinkClient("localhost:18000", [STATION], broker)
    trace = Trace(np.arange(201, dtype=np.int32), header={
        "network": "AU", "station": "DRS", "location": "00", "channel": "BHZ",
        "sampling_rate": 20, "starttime": UTCDateTime(time.time() - {"stale": 120, "expired": 86400, "future": -30}.get(failure, 11)),
    })
    client.on_data(trace)
    assert marker.exists() == (failure is None)
    if failure in ("expired", "future"):
        broker.send.assert_not_called()
        display.assert_not_called()
        assert raw.call_count == int(failure == "expired")
        return
    assert broker.send.call_args.kwargs["key"] == b"AU.DRS"
    assert json.loads(broker.send.call_args.args[1])["npts"] == 201
    assert raw.call_args.args[0] == "ori_AU.DRS..BHZ"
    assert display.call_args.args[0] == "AU.DRS..BHZ"
    assert json.loads(display.call_args.args[1])["npts"] == 51


def test_incomplete_or_disabled_stations_do_not_start_workers():
    db = Mock()
    db.org_stations.distinct.return_value = []
    assert ingest.active_stations(db) == []
    db.station.find.assert_not_called()
    db.org_stations.distinct.return_value = [1, 2]
    db.station.find.return_value = [{"_id": 1, "network": "TEST", "code": "UP", "channel": []},
                                    dict(STATION, _id=2)]
    original = ingest.active_stations(db)
    assert original == [dict(STATION, _id=2)]
    db.station.find.return_value = [dict(STATION, _id=2, location="22")]
    assert ingest.active_stations(db) != original


def test_large_subscription_handshake_budget():
    stations = [dict(STATION, code=str(i)) for i in range(85)]
    batches = list(ingest.packets_by_server(stations, 1, 1))
    assert [len(group) for _, group in batches] == [60, 25]
    client = ingest.MySeedLinkClient("localhost:18000", batches[0][1], Mock())
    assert 90 < client.conn.timeout < ingest.MAX_SILENCE_SEC
