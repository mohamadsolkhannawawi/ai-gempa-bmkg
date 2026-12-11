#!/bin/bash
# Put all env to be accessible by cron
printenv >> /etc/environment

# Start cron in the background (start_seedlink.sh every 2 h: stops the client, the loop below restarts it)
service cron start

cd /app || exit 1
# Keep the SeedLink client running in the foreground. It exits on purpose when the enabled
# stations change (seedlink_scheduler_roy.exit_when_stations_change) or when start_seedlink.sh
# stops it; the loop starts it again with the new station list. Before, the client ran in the
# background behind `tail -f`, so an exit stopped live ingest until the container restarted.
while true; do
  /usr/local/bin/python -u seedlink_scheduler_app.py
  echo "seedlink client exited ($?), starting again in 5 s"
  sleep 5
done
