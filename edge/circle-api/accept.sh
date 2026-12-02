#!/usr/bin/env bash
# Acceptance checks against the public address.
# Run: bash edge/circle-api/accept.sh [base]
# Exit code 0 only when every check passes. The flow creates one test circle
# that is removed by the Worker's normal retention policy.
set -u

BASE="${1:-https://12sgi.com/games/api/konane}"
UA="Mozilla/5.0"
GAME_ORIGINS=(
  "https://apps-4410639039148905.apps.fbsbx.com"
  "https://apps-1659992322447645.apps.fbsbx.com"
  "https://apps-29793816056972490.apps.fbsbx.com"
  "https://apps-2351124301958814.apps.fbsbx.com"
)
PASS=0
FAIL=0

call() { curl -s -m 25 -A "$UA" "$@" | tr -d '\r'; }
check() {
  if printf '%s' "$2" | grep -q -E -- "$3"; then
    PASS=$((PASS + 1)); echo "  PASS $1"
  else
    FAIL=$((FAIL + 1)); echo "  FAIL $1 (wanted: $3)"
  fi
}
refuse() {
  if printf '%s' "$2" | grep -q -i -E -- "$3"; then
    FAIL=$((FAIL + 1)); echo "  FAIL $1"
  else
    PASS=$((PASS + 1)); echo "  PASS $1"
  fi
}
show() { printf '$ %s\n' "$1"; printf '%s\n' "$2" | cut -c1-300; }
field() { sed -n "s/.*\"$1\":\"\([^\"]*\)\".*/\1/p"; }

OUT=$(call "$BASE/me")
show "me" "$(printf '%s' "$OUT" | head -c 300)"
check "logged out" "$OUT" '^\{"ok":true,"logged_in":false,"who":null\}$'
OUT=$(call -H "Authorization: Bearer fb:12345" "$BASE/me")
show "me as fb:12345" "$(printf '%s' "$OUT" | head -c 300)"
check "Facebook guest" "$OUT" '^\{"ok":true,"logged_in":true,"who":"fb:12345"\}$'
FORGED="fbsig:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA.eyJhbGdvcml0aG0iOiJITUFDLVNIQTI1NiIsInBsYXllcl9pZCI6IjEyMzQ1In0"
OUT=$(call -H "Authorization: Bearer $FORGED" "$BASE/me")
show "me with a forged Facebook signature" "$(printf '%s' "$OUT" | head -c 300)"
check "forged signature signs nobody in" "$OUT" '^\{"ok":true,"logged_in":false,"who":null\}$'

for ORIGIN in "https://www.facebook.com" "${GAME_ORIGINS[@]}"; do
  OUT=$(call -i -X OPTIONS -H "Origin: $ORIGIN" \
    -H "Access-Control-Request-Method: POST" \
    -H "Access-Control-Request-Headers: authorization" "$BASE/match/new")
  show "preflight from $ORIGIN" "$(printf '%s' "$OUT" | grep -i -E '^HTTP|^access-control')"
  check "204" "$OUT" '^HTTP/[0-9.]+ 204'
  check "origin echoed exactly" "$(printf '%s' "$OUT" | tr 'A-Z' 'a-z')" \
    "^access-control-allow-origin: $(printf '%s' "$ORIGIN" | sed 's/\./\\./g')\$"
done

OUT=$(call -i -H "Origin: https://example.com" "$BASE/me")
refuse "unlisted origin gets no allow header" "$OUT" '^access-control-allow-origin'

WWW_BASE="${BASE/https:\/\/12sgi.com/https:\/\/www.12sgi.com}"
OUT=$(call -i "$WWW_BASE/me")
show "www API route" "$(printf '%s' "$OUT" | grep -i -E '^HTTP|^location:|^content-type:')"
check "www API route answers directly" "$OUT" '^HTTP/[0-9.]+ 200'

NEW=$(call -X POST -H "Authorization: Bearer fb:111" \
  -H "Content-Type: application/json" -d '{}' "$BASE/match/new")
show "new as fb:111" "$(printf '%s' "$NEW" | head -c 300)"
ID=$(printf '%s' "$NEW" | field id)
CODE=$(printf '%s' "$NEW" | field code)
if [ -z "$CODE" ]; then
  echo "FLOW STOPPED: no join code returned."
  echo "RESULT: $PASS passed, $((FAIL + 1)) failed"
  exit 1
fi
check "six character code, seat 0, rev 0" "$NEW" '"code":"[A-Z0-9]{6}".*"seat":0,"rev":0,"state":null'

post() { call -X POST -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "$3" "$BASE/$2"; }
poll() { call -H "Authorization: Bearer $1" "$BASE/match?id=$ID"; }

OUT=$(post fb:222 match/join "{\"code\":\"$CODE\"}")
show "join as fb:222" "$OUT"
check "joined seat 1" "$OUT" '"seat":1,'
OUT=$(post fb:111 match/turn "{\"id\":\"$ID\",\"rev\":0,\"state\":\"move-1\"}")
show "turn rev 0 as fb:111" "$OUT"
check "turn stored, rev 1" "$OUT" '"rev":1,"state":"move-1"'
OUT=$(poll fb:111)
show "poll as fb:111 (waiting for the reply)" "$OUT"
check "fb:111 does not have the turn yet" "$OUT" '"rev":1,.*"your_turn":false,"turn_of":"fb:222"'
OUT=$(poll fb:222)
show "poll as fb:222" "$OUT"
check "fb:222 has the turn" "$OUT" '"your_turn":true,"turn_of":"fb:222"'
OUT=$(post fb:222 match/turn "{\"id\":\"$ID\",\"rev\":1,\"state\":\"move-2\"}")
show "fb:222 replies, rev 1" "$OUT"
check "reply stored, rev 2" "$OUT" '"rev":2,"state":"move-2"'
OUT=$(poll fb:111)
show "poll as fb:111" "$OUT"
check "now fb:111 has the turn" "$OUT" '"rev":2,.*"your_turn":true,"turn_of":"fb:111"'

OUT=$(post fb:222 match/turn "{\"id\":\"$ID\",\"rev\":1,\"state\":\"late\"}")
show "old rev again" "$OUT"
check "stale turn refused" "$OUT" '"ok":false,"error":"stale turn'
OUT=$(post fb:333 match/join "{\"code\":\"$CODE\"}")
show "third player joins" "$OUT"
check "full circle refused" "$OUT" '"ok":false,"error":"that circle has filled"'
OUT=$(call "$BASE/lobby")
show "lobby without sign-in" "$(printf '%s' "$OUT" | head -c 200)"
check "sign in required" "$OUT" '"ok":false,"error":"sign in required"'

echo "RESULT: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ]
