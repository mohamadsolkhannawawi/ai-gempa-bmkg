#!/bin/bash
# Archive the Redis waveform buffers to the SDS archive every ARCHIVE_INTERVAL_SEC seconds.
# The image has no cron (it is not installed, see Dockerfile), so the old crontab never fired and
# the archive was only written once at container start. The loop runs in the foreground so the
# output reaches `docker compose logs archiver`.
cd /app || exit 1
INTERVAL="${ARCHIVE_INTERVAL_SEC:-300}"
while true; do
  /usr/local/bin/python -u archiving_app_replica.py
  sleep "$INTERVAL"
done
