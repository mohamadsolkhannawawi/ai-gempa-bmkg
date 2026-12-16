#!/bin/sh
# Compose supervises this foreground process. No cron jobs or credential copies.
cd /app || exit 1
exec /usr/local/bin/python -u seedlink_scheduler_app.py
