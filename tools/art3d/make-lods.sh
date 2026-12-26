#!/bin/bash
# Builds the lighter far-away copy of every figure (tools/art3d/lod.py) into assets/models/lod/, then rebuilds the
# list the game loads from. Only figures that are new or changed since their copy was made are rebuilt. "Changed" is
# decided by checksum, not by file time: assets/models/lod/made-from.json records which figure file each copy was
# made from (tools/art3d/lod-record.mjs), so a fresh download of the project rebuilds nothing.
# Run: bash tools/art3d/make-lods.sh          (FORCE=1 rebuilds all; BUDGET=7500 is how many triangles a figure may keep, not counting its base)
cd "$(dirname "$0")/../.." || exit 1
BLENDER="${BLENDER:-/opt/homebrew/bin/blender}"
BUDGET="${BUDGET:-7500}"
REC="node tools/art3d/lod-record.mjs"
if [ -n "$FORCE" ]; then todo="$($REC figures)"; else todo="$($REC stale)"; fi || { echo "could not tell which copies are out of date"; exit 1; }
made=0
failed=0
for key in $todo; do
  src="assets/models/$key.glb"
  dst="assets/models/lod/$key.glb"
  if "$BLENDER" -b -P tools/art3d/lod.py -- "$PWD/$src" "$PWD/$dst" "$BUDGET" 2>&1 | grep '^LOD ' && $REC made "$key"; then
    made=$((made + 1))
  else
    echo "FAILED: $src"
    failed=$((failed + 1))
  fi
done
# a copy whose figure no longer exists is removed
for dst in assets/models/lod/units/*.glb assets/models/lod/eidolons/*.glb; do
  [ -f "$dst" ] || continue
  [ -f "assets/models/${dst#assets/models/lod/}" ] || { rm -f "$dst"; echo "removed $dst (its figure is gone)"; }
done
$REC prune
echo "$made lighter copies made"
node tools/art3d/glb.mjs index
[ "$failed" = 0 ]
