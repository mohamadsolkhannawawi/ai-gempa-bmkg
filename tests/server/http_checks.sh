#!/usr/bin/env sh
# HTTP checks through the web container (nginx), for the functional/security test documents:
# security headers, login rate limit, record-stream without token, upload size limit.
#   sh tests/server/http_checks.sh [http://localhost:38006]
# Prints PASS/FAIL per check; sends only wrong credentials for the non-existent user
# "ratelimit-probe" (locked for 15 minutes afterwards), so no real account is affected.
BASE=${1:-http://localhost:${WEB_PORT:-38006}}
fails=0
check() { if [ "$2" = "1" ]; then echo "PASS $1"; else echo "FAIL $1 ($3)"; fails=$((fails + 1)); fi; }

headers=$(curl -s -D - -o /dev/null "$BASE/")
for h in "X-Content-Type-Options: nosniff" "X-Frame-Options: SAMEORIGIN" "Content-Security-Policy:" "Referrer-Policy:" "Permissions-Policy:"; do
  echo "$headers" | grep -qi "^$h" && ok=1 || ok=0
  check "FT-SEC-06 header $h" $ok "missing"
done
echo "$headers" | grep -qi "^Server: nginx/" && ok=0 || ok=1
check "FT-SEC-06 server version hidden" $ok "nginx version visible"

code=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/record-api/")
[ "$code" = "401" ] || [ "$code" = "403" ] && ok=1 || ok=0
check "FT-SEC-07 record-api without token refused" $ok "HTTP $code"

codes=""
for i in $(seq 1 20); do
  codes="$codes $(curl -s -o /dev/null -w "%{http_code}" -H 'Content-Type: application/json' \
    -d '{"username":"ratelimit-probe","password":"wrong"}' "$BASE/api/v1/user/login")"
done
echo "$codes" | grep -q 429 && ok=1 || ok=0
check "FT-SEC-05 login rate limit answers 429" $ok "codes:$codes"
echo "$codes" | grep -q 401 && ok=1 || ok=0
check "FT-AUTH-01 wrong credentials answer 401" $ok "codes:$codes"
echo "$codes" | grep -q 403 && ok=1 || ok=0
check "FT-AUTH lockout: 5th failure answers 403 ACCOUNT_LOCKED" $ok "codes:$codes"

code=$(head -c 30000000 /dev/zero | curl -s -o /dev/null -w "%{http_code}" -F "file=@-;filename=big.mseed" "$BASE/api/v1/runs/upload")
[ "$code" != "413" ] && ok=1 || ok=0
check "FT-WB-08 30 MB upload reaches the API (not 413 from nginx)" $ok "HTTP $code"

echo "$fails failed"
[ "$fails" = 0 ]
