"""Drain original waveform packets to SDS by UTC sample day, once per entrypoint tick."""
import json
import logging
import math
import os
import re
import tempfile
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from filelock import FileLock
from obspy import Stream, Trace, UTCDateTime, read


def owns_key(key, replica_id, replica_count):
    # Partition by the key, not by position in a changing list of pending channels.
    return replica_id is None or zlib.crc32(key.encode()) % replica_count == int(replica_id) - 1


def packet_trace(raw):
    message = json.loads(raw)
    return Trace(np.asarray(message["waveform"], dtype=np.int32), header={
        "network": message["network"], "station": message["station"],
        "location": message.get("location") or "", "channel": message["channel"],
        "starttime": UTCDateTime(message["starttime"]), "sampling_rate": message["sampling_rate"],
    })


def daily_parts(trace):
    """Assign every sample to exactly one day, even for packets spanning midnight."""
    start, rate = trace.stats.starttime, trace.stats.sampling_rate
    if rate <= 0 or not len(trace):
        raise ValueError("invalid waveform rate or empty packet")
    first = 0
    while first < len(trace):
        t = start + first / rate
        midnight = UTCDateTime(t.year, t.month, t.day) + 86400
        stop = min(len(trace), math.ceil((midnight - start) * rate - 1e-7))
        if stop <= first:
            raise ValueError("invalid UTC sample boundary")
        if first == 0 and stop == len(trace):
            yield (t.year, t.julday), trace
        else:
            part = Trace(header=trace.stats.copy())
            part.data = trace.data[first:stop]  # also sets npts for the new record
            part.stats.starttime = t
            yield (t.year, t.julday), part
        first = stop


def write_day(path, day, additions):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = Stream()
    misplaced = False
    if path.exists():
        for trace in read(str(path), format="MSEED"):
            for actual_day, part in daily_parts(trace):
                if actual_day == day:
                    stream.append(part)
                else:
                    misplaced = True
        # Older archivers repeatedly wrote the last packet into the current wall-clock
        # day. Preserve the original outside the SDS filename pattern before correcting it.
        if misplaced:
            backup = path.with_suffix(".mseed.before-utc-fix")
            if not backup.exists():
                os.link(path, backup)
    prior_samples = sum(len(trace) for trace in stream)
    stream.extend(additions)
    # Cleanup only. Keep gaps and do not interpolate missing observations.
    stream.merge(method=-1)
    if not misplaced and sum(len(trace) for trace in stream) == prior_samples:
        return False  # replay after a successful file replace, before the queue was trimmed

    # Readers can continue to use the last complete file during a write.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        with temp_path.open("wb") as output:
            stream.write(output, format="MSEED")
            output.flush()
            os.fsync(output.fileno())
        temp_path.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)
    return True


def archive_channel(client, key, root):
    if not re.fullmatch(r"ori_[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+", key):
        raise ValueError("invalid waveform key")
    channel_id = key[4:]
    network, station, _, channel = channel_id.split(".")
    # Readers also use the station's configured location in the SDS path. Each
    # miniSEED trace retains the actual instrument location sent by SeedLink.
    locks = root / ".locks"
    locks.mkdir(parents=True, exist_ok=True)
    with FileLock(str(locks / f"{channel_id}.lock"), timeout=30):
        messages = client.lrange(key, 0, 2047)
        if not messages:
            return 0
        by_day = defaultdict(list)
        for raw in messages:
            trace = packet_trace(raw)
            if (trace.stats.network, trace.stats.station, trace.stats.channel) != (network, station, channel):
                raise ValueError("waveform and Redis channel do not match")
            for day, part in daily_parts(trace):
                by_day[day].append(part)
        for day, additions in by_day.items():
            year, doy = day
            directory = root / str(year) / network / station / f"{channel}.D"
            write_day(directory / f"{channel_id}.D.{year}.{doy}.mseed", day, additions)
        # Only acknowledge the prefix read above. RPUSH may have appended new data,
        # or the cache may have evicted and recreated the entire key while we wrote.
        with client.pipeline() as pipe:
            pipe.watch(key)
            if pipe.lindex(key, 0) != messages[0] or pipe.lindex(key, len(messages) - 1) != messages[-1]:
                return 0
            pipe.multi()
            pipe.ltrim(key, len(messages), -1)
            pipe.execute()
        return len(messages)


def main():
    from dotenv import load_dotenv
    from redis import Redis
    from configuration.docker_conf import get_replica_id

    load_dotenv("./.env")
    replica = get_replica_id()
    count = int(os.getenv("archive_replica_count", "3"))
    root = Path("/archive")
    client = Redis(host=os.getenv("redis_host", "redis"), port=int(os.getenv("redis_port", "6379")),
                   decode_responses=True)
    keys = sorted({key for key in client.scan_iter(match="ori_*") if owns_key(key, replica, count)})
    archived = failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = {pool.submit(archive_channel, client, key, root): key for key in keys}
        for task, key in tasks.items():
            try:
                archived += task.result()
            except Exception:
                logging.exception("archive failed for %s, leaving buffered samples for retry", key)
                failed += 1
    print(f"archiver replica={replica} channels={len(keys)} packets={archived} failures={failed}")


if __name__ == "__main__":
    main()
