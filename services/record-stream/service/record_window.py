"""Read a single instrument's original samples from the UTC archive and pending queue."""
import json
import re

import numpy as np
from obspy import Trace, UTCDateTime
from obspy.clients.filesystem.sds import Client

SDS_FORMAT = ("{year}/{network}/{station}/{channel}.{sds_type}/"
              "{network}.{station}.{location}.{channel}.{sds_type}.{year}.{doy}.mseed")


def record_window(root, network, station, location, channel, start, end, pending):
    """Return None for a missing window. Never concatenate distinct instruments."""
    if not all(re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in (network, station, channel)):
        raise ValueError("invalid channel")
    if not re.fullmatch(r"[A-Za-z0-9_-]*", location):
        raise ValueError("invalid location")
    start, end = UTCDateTime(start), UTCDateTime(end)
    client = Client(sds_root=str(root))
    # The SDS filename follows the configured location (often blank), whereas
    # miniSEED stores the instrument's actual location (e.g. 00 for AU.DRS).
    # Only the trace selector can be a wildcard, never the archive path.
    client.FMTSTR = SDS_FORMAT.replace("{location}", location)
    stream = client.get_waveforms(network, station, location or "*", channel, start, end)
    for trace in stream:
        trace.data = trace.data.astype(np.float32)
    for raw in pending:
        packet = json.loads(raw)
        if (packet["network"], packet["station"], packet["channel"]) != (network, station, channel):
            continue
        instrument = packet.get("location") or ""
        if location and location != instrument:
            continue
        trace = Trace(np.asarray(packet["waveform"], dtype=np.float32), header={
            "network": network, "station": station, "channel": channel,
            "location": instrument, "sampling_rate": packet["sampling_rate"],
            "starttime": UTCDateTime(packet["starttime"]),
        })
        if trace.stats.endtime < start or trace.stats.starttime > end:
            continue
        trace.trim(start, end, nearest_sample=False)
        if len(trace):
            stream.append(trace)
    if not stream:
        return None
    if len({t.id for t in stream}) != 1:
        raise ValueError("ambiguous instrument location")
    # Merge exact duplicates produced while the archive is draining. Missing
    # samples stay masked and serialize to JSON null, including across midnight.
    stream.merge()
    record = stream[0]
    info = record.stats
    return {
        "time_start": str(info.starttime), "time_end": str(info.endtime),
        "sampling_rate": info.sampling_rate, "delta": info.delta,
        "location": info.location, "npts": info.npts, "station": station,
        "network": network, "channel": channel, "waveform": record.data.tolist(),
    }
