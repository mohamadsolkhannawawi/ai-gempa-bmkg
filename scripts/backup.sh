#!/bin/sh
# One backup run: gzip mongodump of the database plus a mirror of the waveform archive, into
# /backups (= BACKUP_PATH on the host). Runs inside the `backup` compose service (mongo:4.4 image),
# which calls it once a day; for a one-off run from the repo root:
#   docker compose --profile backup run --rm backup sh /scripts/backup.sh
set -eu
DB="${MONGO_DB_NAME:-sispro-tews}"
HOST="${MONGO_HOST:-mongodb}:${MONGO_PORT:-27017}"
KEEP="${BACKUP_KEEP_DAYS:-14}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p /backups/mongo /backups/archive

DUMP="/backups/mongo/$DB-$STAMP.archive.gz"
mongodump --quiet --host "$HOST" --db "$DB" --archive="$DUMP.part" --gzip
mv "$DUMP.part" "$DUMP"   # restore_test.sh never picks a half-written dump
find /backups/mongo -name '*.archive.gz' -mtime +"$KEEP" -delete
find /backups/mongo -name '*.part' -mmin +1440 -delete   # leftovers of interrupted runs
echo "[backup] $DUMP ($(du -h "$DUMP" | cut -f1))"

# Archive: copy new and changed files only. The mirror follows the archive's own retention
# (cp -p keeps the original mtime), so it does not grow past ARCHIVE_RETENTION_DAYS.
if [ -d /archive ]; then
  cp -Rpu /archive/. /backups/archive/
  find /backups/archive -type f -mtime +"${ARCHIVE_RETENTION_DAYS:-90}" -delete
  echo "[backup] archive mirrored ($(du -sh /backups/archive | cut -f1))"
fi
echo "[backup] done $STAMP"
