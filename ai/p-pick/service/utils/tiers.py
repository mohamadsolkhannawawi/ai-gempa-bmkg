"""Per-tier work for P-Pick beyond the AIC detector (DESIGN §5.2): a 3-component station buffer,
SNR, CNN confirmation, pick quality and timing uncertainty. Fields a tier does not compute are
left out of the pick, never filled with placeholders."""
import numpy as np
from obspy import UTCDateTime
from obspy.signal.trigger import aic_simple

from seisra_pipeline.buffer import SAMPLE_RATE, StationBuffer  # noqa: F401  (re-exported for pick_service)

NORM_CONST = 1000  # same normalisation LocMag applies to the 160x3 window
CNN_WINDOW = 160  # model input: 8 s at 20 Hz, components Z, N, E
LOCMAG_BEFORE_SEC = 5  # LocMag expects the window to start 5 s before the pick


def stack(window: dict, n_samples: int) -> np.ndarray:
    """(n, 3) array in Z, N, E order; a missing component is replaced by Z, as LocMag does."""
    base = window.get("Z")
    if base is None:
        base = next(iter(window.values()))
    return np.stack([window.get(c, base) for c in ("Z", "N", "E")], axis=-1)


def snr_db(z: np.ndarray, pick_index: int, seconds: float = 2.0):
    n = int(seconds * SAMPLE_RATE)
    before, after = z[max(0, pick_index - n) : pick_index], z[pick_index : pick_index + n]
    if len(before) < n // 2 or len(after) < n // 2:
        return None
    noise = np.sqrt(np.mean((before - before.mean()) ** 2))
    signal = np.sqrt(np.mean((after - before.mean()) ** 2))
    if noise <= 0:
        return None
    return round(float(20 * np.log10(signal / noise)), 2)


def cnn_confidence(model, window3: np.ndarray) -> float:
    x = (window3 - window3[0]) / NORM_CONST
    return round(float(model.predict(x[np.newaxis, ...], verbose=0)[0][0]), 4)


def pick_quality(confidence, snr):
    snr = snr if snr is not None else 0
    if confidence >= 0.8 and snr >= 10:
        return "A"
    if confidence >= 0.6 and snr >= 5:
        return "B"
    return "C"


def uncertainty_sec(window: dict, centre_index: int, half_seconds: float = 2.0):
    """Spread of the AIC minimum across components around the pick; at least one sample."""
    n = int(half_seconds * SAMPLE_RATE)
    times = []
    for samples in window.values():
        seg = samples[max(0, centre_index - n) : centre_index + n]
        if len(seg) < 8:
            continue
        aic = aic_simple(seg)
        aic[~np.isfinite(aic)] = np.inf
        times.append(int(np.argmin(aic)) / SAMPLE_RATE)
    if len(times) < 2:
        return None
    return round(max(float(np.std(times)), 1.0 / SAMPLE_RATE), 3)


def enrich_pick(timestamp, params, buffer, scope, station_key, model_loader):
    """Apply the tier's extra steps to one AIC pick. Returns the pick dict, or None when the tier rejects it."""
    pick_time = UTCDateTime(timestamp)
    pick = {"timestamp": str(pick_time)}
    t0 = pick_time - LOCMAG_BEFORE_SEC
    window = buffer.window(scope, station_key, t0, CNN_WINDOW)
    if not window:
        return pick if params["algorithm"] == "aic" else None
    if params.get("require_components") and len(window) < params["require_components"]:
        return None
    pick_index = LOCMAG_BEFORE_SEC * SAMPLE_RATE
    z = window.get("Z", next(iter(window.values())))
    snr = snr_db(z, pick_index) if params.get("snr") else None
    if snr is not None:
        pick["snr_db"] = snr
    if "cnn" in params["algorithm"]:
        confirm = buffer.window(scope, station_key, pick_time - CNN_WINDOW / SAMPLE_RATE / 2, CNN_WINDOW)
        confidence = cnn_confidence(model_loader(), stack(confirm or window, CNN_WINDOW))
        if confidence < params["prob_threshold"]:
            return None
        pick["confidence"] = confidence
        if params.get("quality"):
            pick["pick_quality"] = pick_quality(confidence, snr)
    if params.get("uncertainty"):
        value = uncertainty_sec(window, pick_index)
        if value is not None:
            pick["uncertainty_sec"] = value
    pick["window"] = {c: v.tolist() for c, v in window.items()}  # for LocMag; not stored in MongoDB
    pick["window_start"] = str(t0)
    return pick
