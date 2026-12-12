#!/bin/bash
# Periodic refresh (crontab): stop the SeedLink client; the loop in entrypoint.sh starts it again.
pkill -f seedlink_scheduler_app.py && echo "seedlink client stopped for the periodic restart"
