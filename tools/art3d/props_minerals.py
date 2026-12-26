"""The minerals of the Last Lit Lands: rocks, crystals, salt and basalt.

  /opt/homebrew/bin/blender -b -P tools/art3d/props_minerals.py -- rock-a          (several names, or: all; add dry)

This is the one entry for every mineral model. The models themselves are in the family scripts, each of which can
also be run by itself, and their shared parts are in props_minerals_parts.py:

  props_minerals_rocks.py      rock-a to rock-e
  props_minerals_crystals.py   crystal-a to crystal-d
  props_minerals_salt.py       salt-a to salt-c
  props_minerals_basalt.py     basalt-a to basalt-c
"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from propkit import run
import props_minerals_rocks, props_minerals_crystals, props_minerals_salt, props_minerals_basalt

MODELS = {}
for family in (props_minerals_rocks, props_minerals_crystals, props_minerals_salt, props_minerals_basalt): MODELS.update(family.MODELS)
if __name__ == '__main__': run(MODELS)
