#!/bin/bash
# Builds the lighter far-away copy of every figure (tools/art3d/lod.py) into assets/models/lod/, then rebuilds the
# list the game loads from. Only figures that are new or changed since their copy was made are rebuilt.
# Run: bash tools/art3d/make-lods.sh          (FORCE=1 rebuilds all; BUDGET=7500 is how many triangles a figure may keep, not counting its base)
cd "$(dirname "$0")/../.." || exit 1
BLENDER="${BLENDER:-/opt/homebrew/bin/blender}"
BUDGET="${BUDGET:-7500}"
made=0
for src in assets/models/units/*.glb assets/models/eidolons/*.glb; do
  [ -f "$src" ] || continue
  dst="assets/models/lod/${src#assets/models/}"
  if [ -n "$FORCE" ] || [ ! -f "$dst" ] || [ "$src" -nt "$dst" ]; then
    "$BLENDER" -b -P tools/art3d/lod.py -- "$PWD/$src" "$PWD/$dst" "$BUDGET" 2>&1 | grep '^LOD ' || echo "FAILED: $src"
    made=$((made + 1))
  fi
done
# a copy whose figure no longer exists is removed
for dst in assets/models/lod/units/*.glb assets/models/lod/eidolons/*.glb; do
  [ -f "$dst" ] || continue
  [ -f "assets/models/${dst#assets/models/lod/}" ] || { rm -f "$dst"; echo "removed $dst (its figure is gone)"; }
done
echo "$made lighter copies made"
node tools/art3d/glb.mjs index
