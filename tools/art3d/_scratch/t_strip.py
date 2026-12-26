# Stack several preview images (given as args) into one vertical strip, to compare figures side by side.
import sys, os, numpy as np, bpy
args = sys.argv[sys.argv.index('--') + 1:]; out = args[0]; rows = []
for p in args[1:]:
    im = bpy.data.images.load(p); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); rows.append(a.reshape(h, w, 4)[::-1, :, :3])
W = max(r.shape[1] for r in rows)
rows = [np.concatenate([r, np.zeros((r.shape[0], W - r.shape[1], 3), np.float32)], 1) for r in rows]
sheet = np.concatenate(rows, 0)[::-1]
h, w = sheet.shape[:2]; im = bpy.data.images.new('strip', w, h); rgba = np.ones((h, w, 4), np.float32); rgba[:, :, :3] = sheet
im.pixels.foreach_set(rgba.ravel()); im.filepath_raw = out; im.file_format = 'PNG'; im.save(); print('STRIP', out, w, h)
