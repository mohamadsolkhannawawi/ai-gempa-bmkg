"""20 Hz, 3-component rolling waveform buffer per scope and station, in redis-ai.

P-Pick writes it for every chunk; Phase Arrival reads the window after a pick from it. The
scope is `live` (identical data for every live lane) or a Workbench run id."""
import json

import numpy as np
from obspy import UTCDateTime

SAMPLE_RATE = 20
KEEP_SEC_LIVE = 60
# shortcut: a Workbench run is streamed faster than real time (runner RUNNER_SPEEDUP), so its
# buffer keeps more data; a much faster runner would need Phase Arrival to read the run file instead
KEEP_SEC_RUN = 300
COMPONENTS = ("Z", "N", "E")


class StationBuffer:
    def __init__(self, redis_client, ttl=600):
        self.r = redis_client
        self.ttl = ttl

    @staticmethod
    def key(scope, station_key, component):
        return f"buf:{scope}:{station_key}:{component}"

    def append(self, scope, station_key, component, starttime, samples):
        key = self.key(scope, station_key, component)
        delta = 1.0 / SAMPLE_RATE
        start = UTCDateTime(starttime)
        data = list(samples)
        raw = self.r.get(key)
        if raw is not None:
            cached = json.loads(raw)
            cached_start = UTCDateTime(cached["start"])
            cached_end = cached_start + len(cached["samples"]) * delta
            gap = start - cached_end
            if -len(data) * delta < gap <= delta:  # contiguous or overlapping: keep the new part only
                skip = max(0, int(round(-gap * SAMPLE_RATE)))
                data = cached["samples"] + data[skip:]
                start = cached_start
        keep = (KEEP_SEC_LIVE if scope == "live" else KEEP_SEC_RUN) * SAMPLE_RATE
        if len(data) > keep:
            start += (len(data) - keep) * delta
            data = data[-keep:]
        self.r.set(key, json.dumps({"start": str(start), "samples": data}), ex=self.ttl)

    def _read(self, scope, station_key, component):
        raw = self.r.get(self.key(scope, station_key, component))
        return None if raw is None else json.loads(raw)

    def end_time(self, scope, station_key):
        """Time of the newest sample of the vertical (or any) component."""
        for component in COMPONENTS:
            cached = self._read(scope, station_key, component)
            if cached:
                return UTCDateTime(cached["start"]) + len(cached["samples"]) / SAMPLE_RATE
        return None

    def window(self, scope, station_key, t0, n_samples, pad=True) -> dict:
        """{component: np.array starting at t0}. Missing components are absent. With pad=False a
        component that does not reach n_samples is returned shorter; with pad=True it is padded
        with its newest sample."""
        out = {}
        for component in COMPONENTS:
            cached = self._read(scope, station_key, component)
            if cached is None:
                continue
            offset = int(round((UTCDateTime(t0) - UTCDateTime(cached["start"])) * SAMPLE_RATE))
            samples = cached["samples"]
            if offset < 0 or offset >= len(samples):
                continue
            chunk = samples[offset: offset + n_samples]
            if pad and len(chunk) < n_samples:
                chunk = chunk + [chunk[-1]] * (n_samples - len(chunk))
            out[component] = np.asarray(chunk, dtype=float)
        return out
