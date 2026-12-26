#!/bin/bash
# Rebuild every figure (8 house units + 6 eidolons) from its script, check each one, then refresh the model index.
#   tools/art3d/fig_all.sh            all 14, one after another (about 30 to 60 seconds each)
#   tools/art3d/fig_all.sh vael_blade glass_seraph      only these
# Progress and the checker's line for each figure go to the terminal and to tools/art3d/_preview/build-figures.log
cd "$(dirname "$0")" || exit 1
BLENDER=${BLENDER:-/opt/homebrew/bin/blender}
LOG=_preview/build-figures.log
ALL="vael_blade vael_champion morrow_blade morrow_champion thorne_blade thorne_champion ilex_blade ilex_champion cinder_hound glass_seraph umbral_stag pyre_wyrm solar_colossus eclipse_moth"
NAMES=${*:-$ALL}
echo "== build started $(date '+%Y-%m-%d %H:%M:%S')" | tee -a "$LOG"
fail=0; n=0; total=$(echo $NAMES | wc -w | tr -d ' ')
for name in $NAMES; do
  n=$((n + 1))
  if [ ! -f "fig_$name.py" ]; then echo "[$n/$total] $name: NO SCRIPT fig_$name.py" | tee -a "$LOG"; fail=1; continue; fi
  out=$("$BLENDER" -b -P "fig_$name.py" 2>&1)
  line=$(echo "$out" | grep -E "^CHECK " | grep -v "CHECK PASS" | tail -1)
  if echo "$out" | grep -q "^CHECK PASS"; then echo "[$n/$total] PASS  $line" | tee -a "$LOG"
  else echo "[$n/$total] FAIL  $name  $line" | tee -a "$LOG"; echo "$out" | grep -E "Error|Traceback|FAIL|line [0-9]+" | tail -8 | tee -a "$LOG"; fail=1; fi
done
(cd ../.. && node tools/art3d/glb.mjs index) 2>&1 | tail -3 | tee -a "$LOG"
echo "== build finished $(date '+%Y-%m-%d %H:%M:%S')  (failures: $fail)" | tee -a "$LOG"
exit $fail
