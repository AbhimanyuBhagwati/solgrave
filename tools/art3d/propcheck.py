"""Look inside every delivered prop file and say what does not match the README's file rules.

  python3 tools/art3d/propcheck.py            (all of assets/models/props)
  python3 tools/art3d/propcheck.py NAME ...   (only these)

Plain Python, no Blender. It reads the .glb itself, so it sees what the game will load. It checks, per file:
no cameras, lights, skins, animations, images, textures or extensions (but the one that carries emission strength); material names from the README list, plain
factors only, two-sided only where the game draws two-sided (leaf, blossom, reed); `glow` emission strength 3 to 8 and nothing else emissive; every primitive has NORMAL and a
float RGB COLOR_0 whose values lie in 0.3..1.0; nothing below the ground; triangle count. glb.mjs remains the judge
of size and budget: this only adds what it does not look at.
"""
import json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__)); PROPS = os.path.normpath(os.path.join(HERE, '..', '..', 'assets', 'models', 'props'))
NAMES = 'rock stone stone_dark wood bark leaf blossom moss reed glass salt basalt bone bronze trim roof plaster cloth dark glow'.split()
TWO_SIDED = ('leaf', 'blossom', 'reed')
COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load(path):
    with open(path, 'rb') as f: data = f.read()
    magic, version, length = struct.unpack_from('<4sII', data, 0)
    if magic != b'glTF': raise ValueError('not a .glb file')
    off = 12; doc = None; blob = b''
    while off < length:
        n, kind = struct.unpack_from('<I4s', data, off); body = data[off + 8:off + 8 + n]; off += 8 + n
        if kind == b'JSON': doc = json.loads(body)
        elif kind == b'BIN\x00': blob = body
    return doc, blob

def values(doc, blob, i):
    a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]; code, size = COMP[a['componentType']]; w = WIDTH[a['type']]
    start = v.get('byteOffset', 0) + a.get('byteOffset', 0); stride = v.get('byteStride') or size * w
    return [struct.unpack_from('<%d%s' % (w, code), blob, start + k * stride) for k in range(a['count'])]

def look(path):
    doc, blob = load(path); bad = []; tris = 0; verts = 0; lo = hi = None; ymin = 1e9; mats = []
    for key in ('cameras', 'skins', 'animations', 'images', 'textures', 'samplers'):
        if doc.get(key): bad.append('has %s' % key)
    ext = [e for e in doc.get('extensionsUsed', []) if e != 'KHR_materials_emissive_strength']     # that one is how a file says "emission strength 5"
    if ext: bad.append('uses extensions: %s' % ', '.join(ext))
    for m in doc.get('materials', []):
        nm = m.get('name', '?'); mats.append(nm); pbr = m.get('pbrMetallicRoughness', {})
        if nm not in NAMES: bad.append('material "%s" is not in the README list' % nm)
        if any(k.endswith('Texture') for k in list(m) + list(pbr)): bad.append('material "%s" has a texture' % nm)
        if bool(m.get('doubleSided')) != (nm in TWO_SIDED): bad.append('material "%s" is %s' % (nm, 'two-sided' if m.get('doubleSided') else 'one-sided'))
        k = m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1.) if m.get('emissiveFactor') else 0.
        if nm == 'glow' and not 3 <= k <= 8: bad.append('glow emission strength is %.1f, the README asks for 3 to 8' % k)
        if nm != 'glow' and k: bad.append('material "%s" is emissive' % nm)
    for mesh in doc.get('meshes', []):
        for p in mesh['primitives']:
            at = p['attributes']; n = doc['accessors'][at['POSITION']]['count']; verts += n
            tris += (doc['accessors'][p['indices']]['count'] if 'indices' in p else n) // 3
            if 'NORMAL' not in at: bad.append('a primitive has no normals')
            if 'COLOR_0' not in at: bad.append('a primitive has no COLOR_0'); continue
            a = doc['accessors'][at['COLOR_0']]
            if a['componentType'] != 5126 or a['type'] != 'VEC3': bad.append('COLOR_0 is %s %s, not float VEC3' % (a['componentType'], a['type'])); continue
            c = values(doc, blob, at['COLOR_0']); mn = min(min(x) for x in c); mx = max(max(x) for x in c)
            lo = mn if lo is None else min(lo, mn); hi = mx if hi is None else max(hi, mx)
            ymin = min(ymin, doc['accessors'][at['POSITION']]['min'][1])
    scene_nodes = doc.get('nodes', [])
    if any('matrix' in n or 'rotation' in n or 'scale' in n or any(abs(t) > 1e-6 for t in n.get('translation', [0])) for n in scene_nodes): bad.append('a node is moved, turned or scaled')
    if lo is not None and (lo < .3 - 2e-3 or hi > 1 + 2e-3): bad.append('COLOR_0 runs %.3f..%.3f, outside 0.3..1.0' % (lo, hi))
    if ymin < -.03: bad.append('lowest point %.3f is under the ground' % ymin)
    return dict(tris=tris, verts=verts, lo=lo, hi=hi, mats=mats, bad=bad, size=os.path.getsize(path))

def main():
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(PROPS) if f.endswith('.glb')); worst = 0
    for nm in names:
        path = os.path.join(PROPS, nm + '.glb')
        try: r = look(path)
        except Exception as e: print('%-18s CANNOT READ: %r' % (nm, e)); worst += 1; continue
        print('%-18s %5d tris %5d verts %5.2f MB  colour %.2f..%.2f  %-40s %s' % (nm, r['tris'], r['verts'], r['size'] / 1e6, r['lo'] or 0, r['hi'] or 0, ', '.join(sorted(r['mats'])),
              'ok' if not r['bad'] else 'PROBLEM: ' + '; '.join(sorted(set(r['bad'])))))
        worst += bool(r['bad'])
    print('%d files, %d with problems' % (len(names), worst)); return 1 if worst else 0

if __name__ == '__main__': sys.exit(main())
