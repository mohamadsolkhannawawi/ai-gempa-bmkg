import json
import sys
from pathlib import Path

import numpy as np
import pytest
from obspy import Trace, UTCDateTime

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'service'))
from record_window import record_window

T = UTCDateTime('2026-12-15T13:28:40Z')


def put(root, data, location='00', configured='', start=T):
    folder = root / str(start.year) / 'AU' / 'DRS' / 'BHZ.D'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'AU.DRS.{configured}.BHZ.D.{start.year}.{start.julday}.mseed'
    tr = Trace(np.asarray(data, dtype=np.int32),
               header=dict(network='AU', station='DRS', location=location, channel='BHZ',
                           sampling_rate=1, starttime=start))
    tr.write(str(path), format='MSEED')


def packet(start, data, location='00'):
    return json.dumps(dict(network='AU', station='DRS', location=location, channel='BHZ',
                           sampling_rate=1, starttime=str(start), waveform=data))


def window(root, messages=(), location='', start=T):
    return record_window(root, 'AU', 'DRS', location, 'BHZ', start, start + 6, messages)


def test_blank_station_preserves_instrument_and_ignores_adjacent_file(tmp_path):
    put(tmp_path, [1, 2, 3])
    put(tmp_path, [4, 5, 6], location='01', configured='01')
    result = window(tmp_path)
    assert result['location'] == '00'
    assert result['waveform'] == [1, 2, 3]
    assert window(tmp_path, location='01')['waveform'] == [4, 5, 6]
    assert window(tmp_path, location='02') is None


def test_gaps_and_duplicate_archive_tail_are_not_fabricated(tmp_path):
    put(tmp_path, [1, 2])
    result = window(tmp_path, [packet(T, [1, 2]), packet(T + 4, [5, 6, 7, 8])])
    assert result['waveform'] == [1, 2, None, None, 5, 6, 7]
    assert result['time_end'] == str(T + 6)


def test_redis_partial_overlap_and_empty_window(tmp_path):
    assert window(tmp_path) is None
    data = window(tmp_path, [packet(T - 1, [9, 8, 7], '')])
    assert data['time_start'] == str(T)
    assert data['waveform'] == [8, 7]


def test_ambiguous_location_is_not_mixed(tmp_path):
    put(tmp_path, [1, 2])
    with pytest.raises(ValueError, match='ambiguous'):
        window(tmp_path, [packet(T + 2, [4, 5], '01')])


def test_midnight(tmp_path):
    start = UTCDateTime('2026-12-31T23:59:58Z')
    put(tmp_path, [10, 20], start=start)
    put(tmp_path, [30, 40], start=start + 2)
    assert window(tmp_path, start=start)['waveform'] == [10, 20, 30, 40]
