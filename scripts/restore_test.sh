#!/bin/sh
# Restore test: load the newest dump from /backups/mongo into a temporary database, compare
# document counts per collection with the live database, print a table, drop the temporary
# database. Needs free disk for one more copy of the database. From the repo root:
#   docker compose --profile backup run --rm backup sh /scripts/restore_test.sh
# PASS = same count. WARN = both have data but counts differ (writes or retention since the
# dump). FAIL = the source has documents and the restored collection has none. Exit 1 on FAIL.
set -eu
DB="${MONGO_DB_NAME:-sispro-tews}"
TMP="${DB}_restore_test"
HOST="${MONGO_HOST:-mongodb}:${MONGO_PORT:-27017}"
DUMP=$(ls -1t /backups/mongo/*.archive.gz 2>/dev/null | head -1 || true)
[ -n "$DUMP" ] || { echo "no dump in /backups/mongo"; exit 1; }
echo "Restore test: $DUMP -> $TMP"

trap 'mongo --quiet --host "$HOST" "$TMP" --eval "db.dropDatabase()" >/dev/null 2>&1 || true' EXIT
mongorestore --quiet --host "$HOST" --archive="$DUMP" --gzip --drop \
  --nsInclude="$DB.*" --nsFrom="$DB.*" --nsTo="$TMP.*"

mongo --quiet --host "$HOST" --eval '
  var src = db.getSiblingDB("'"$DB"'"), dst = db.getSiblingDB("'"$TMP"'"), failed = 0;
  print("| Koleksi | Sumber | Restore | Hasil |\n|---|---|---|---|");
  src.getCollectionNames().filter(function (c) { return c.indexOf("system.") !== 0; }).forEach(function (c) {
    var a = Number(src.getCollection(c).estimatedDocumentCount()), b = Number(dst.getCollection(c).estimatedDocumentCount());
    var result = a === b ? "PASS" : (b > 0 ? "WARN" : "FAIL");
    if (result === "FAIL") failed++;
    print("| " + c + " | " + a + " | " + b + " | " + result + " |");
  });
  print(failed ? "\nHasil: GAGAL (" + failed + " koleksi kosong setelah restore)" : "\nHasil: LULUS");
  quit(failed ? 1 : 0);'
