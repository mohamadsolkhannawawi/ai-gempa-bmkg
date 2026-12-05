"""P-Pick high tier diagnostic: CNN confidence on the Palu sample, run inside the p-pick container.

    docker compose cp samples/palu-2018-mseed.zip p-pick:/tmp/palu.zip
    docker compose cp samples/picks.csv p-pick:/tmp/picks.csv
    docker compose cp tests/server/diag_cnn.py p-pick:/app/diag_cnn.py
    docker compose exec p-pick python diag_cnn.py /tmp/palu.zip /tmp/picks.csv

Prints the confidence for windows at the theoretical P time (as P-Pick high builds them) and
for a noise window 40 s earlier. The high tier keeps a pick only if confidence >= prob_threshold.
"""
import csv
import io
import sys
import zipfile

import tensorflow as tf
from obspy import UTCDateTime, read

from utils.tiers import CNN_WINDOW, LOCMAG_BEFORE_SEC, SAMPLE_RATE, cnn_confidence, stack

model = tf.keras.models.load_model("./models/cnnset_8s_20hz_0.h5", compile=False)
stream = read(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read("palu-2018.mseed")))
seconds = CNN_WINDOW / SAMPLE_RATE

print(f"{'station':8s} {'centred':>8s} {'locmag':>8s} {'noise':>8s}")
for row in csv.DictReader(open(sys.argv[2])):
    if row["phase"] != "P":
        continue
    traces = stream.select(station=row["station"])
    p = UTCDateTime(row["time_utc"])
    scores = []
    for t0 in (p - seconds / 2, p - LOCMAG_BEFORE_SEC, p - 40):
        window = {tr.stats.channel[-1]: tr.slice(t0, t0 + seconds).data[:CNN_WINDOW].astype(float) for tr in traces}
        window = {c: w for c, w in window.items() if len(w) == CNN_WINDOW}
        scores.append(cnn_confidence(model, stack(window, CNN_WINDOW)) if window else float("nan"))
    print(f"{row['station']:8s} " + " ".join(f"{s:8.4f}" for s in scores))
