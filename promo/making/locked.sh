#!/bin/sh
# Runs one long job while holding the shared render lock (promo/BRIEF.md): waits for the lock (trying every 10
# seconds, and not within 60 seconds of having given it back), writes this film's name into it, and gives it up
# the moment the job ends or fails. One turn is one job of ten minutes or less.   sh locked.sh COMMAND ARGS…
HERE="$(cd "$(dirname "$0")" && pwd)"
LOCK="$(cd "$HERE/.." && pwd)/render.lock"
GIVEN="$HERE/build/lock-given"
START=$(date +%s)
if [ -f "$GIVEN" ]; then
  since=$(( START - $(cat "$GIVEN") ))
  if [ "$since" -lt 60 ]; then
    echo "$(date '+%H:%M:%S') gave the lock back $since s ago: waiting $(( 60 - since )) s before asking again"
    sleep $(( 60 - since ))
  fi
fi
said=0
until mkdir "$LOCK" 2>/dev/null; do
  echo "$(date '+%H:%M:%S') waiting for the render lock (held by: $(cat "$LOCK/who" 2>/dev/null))"
  if [ "$said" = 0 ] && [ $(( $(date +%s) - START )) -gt 900 ]; then
    echo "$(date '+%Y-%m-%d %H:%M') making: has waited more than 15 minutes for the render lock" >> "$HERE/../progress.log"
    said=1
  fi
  sleep 10
done
echo making > "$LOCK/who"
trap 'rm -r "$LOCK"; date +%s > "$GIVEN"; echo "$(date +%H:%M:%S) lock given up"' EXIT
trap 'exit 130' INT TERM
echo "$(date '+%H:%M:%S') lock taken"
"$@"
