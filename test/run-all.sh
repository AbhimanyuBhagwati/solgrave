#!/bin/bash
# Runs every check of Solgrave, one after another, and prints one line for each. Takes about a quarter of an hour.
#
#   bash test/run-all.sh           everything
#   QUICK=1 bash test/run-all.sh   leaves out the three extra real-click games (about six minutes)
#
# It starts Solgrave's own small server (tools/serve.py, this Mac only) unless one for this folder is already running;
# that server stops by itself when it has been idle. The full output of each check is kept in test/shots/logs/.
cd "$(dirname "$0")/.." || exit 1
PY=""
for P in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do [ -x "$P" ] && PY="$P" && break; done
[ -n "$PY" ] || { echo "python3 not found"; exit 1; }
command -v node >/dev/null || { echo "node not found"; exit 1; }

ADDR="$(mktemp)"
SOLGRAVE_IDLE=1500 SOLGRAVE_GRACE=600 nohup "$PY" tools/serve.py --no-open > "$ADDR" 2>/dev/null &
for i in $(seq 1 60); do [ -s "$ADDR" ] && break; sleep 0.1; done
export URL="$(head -1 "$ADDR" | sed 's|/?app=1||')"
rm -f "$ADDR"
[ -n "$URL" ] || { echo "the server did not start"; exit 1; }
echo "serving at $URL"
mkdir -p test/shots/logs
FAILED=0

# check NAME COMMAND...: runs it, keeps its output, prints PASS or FAIL with its last line that says something
check() {
  local name="$1"; shift
  local log="test/shots/logs/$name.log" t0=$SECONDS
  if "$@" > "$log" 2>&1; then local r=PASS; else local r=FAIL; FAILED=$((FAILED + 1)); fi
  printf '%-5s %-34s %4ss  %s\n' "$r" "$name" "$((SECONDS - t0))" "$(grep -v '^no page errors$' "$log" | tail -1 | cut -c1-150)"
}
D="node tools/drive.mjs"

check rules-simulation            node test/sim.js
check land-shape                  node test/land-check.mjs
check models                      node test/models-check.mjs
check sounds                      $D test/audio-check.mjs test/shots
check map-controls                $D test/controls.mjs test/shots
check computer-plays-all          $D test/browser-auto.mjs test/shots
check real-clicks-thorne-1440     $D test/browser-human.mjs test/shots
if [ -z "$QUICK" ]; then
  check real-clicks-march-ilex    env MARCH=1 HOUSE=3 SEED=8 $D test/browser-human.mjs test/shots/march
  check real-clicks-ilex-1920     env W=1920 H=1080 SEED=5 HOUSE=3 $D test/browser-human.mjs test/shots/big
  check real-clicks-vael-2560     env W=2560 H=1440 SEED=23 HOUSE=0 Q=high $D test/browser-human.mjs test/shots/huge
  check real-clicks-morrow-low    env SEED=7 HOUSE=1 Q=low $D test/browser-human.mjs test/shots/lowq
  check real-clicks-small-1280    env W=1280 H=720 $D test/browser-human.mjs test/shots/small
fi
check title-screen                $D test/title-shot.mjs test/shots
check world-pictures              $D test/world-shots.mjs test/shots
check animations-filmed           $D test/world-motion.mjs test/shots/motion
check speed-retina-size           env W=1728 H=1117 DPR=2 $D test/speed.mjs test/shots

echo
if [ "$FAILED" = 0 ]; then echo "all checks passed"; else echo "$FAILED check(s) failed: see test/shots/logs/"; fi
exit "$FAILED"
