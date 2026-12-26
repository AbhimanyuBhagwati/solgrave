# Height of the top of the head of every humanoid figure, as posed (README: blade 4.0 +- 0.2, champion 5.2 +- 0.2).
#   blender -b -P _scratch/t_headtop.py        (builds each figure in memory; nothing is exported or rendered)
import sys, os, runpy, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.join(HERE, '..'); sys.path.insert(0, ART)
import figkit
figkit.finish = lambda *a, **k: True; figkit.quicklook = lambda *a, **k: None; figkit.render_preview = lambda *a, **k: None
for f in sorted(glob.glob(os.path.join(ART, 'fig_*.py'))):
    name = os.path.basename(f)[4:-3]
    if name in ('lineup',): continue
    try:
        ns = runpy.run_path(f, run_name='__probe__')
    except SystemExit: ns = {}
    except Exception as e:
        print('HEADTOP %-16s error: %s' % (name, e)); continue
    rig = ns.get('rig')
    if rig is None or 'top' not in getattr(rig, 'J', {}): print('HEADTOP %-16s (no humanoid rig)' % name); continue
    kind = rig.kind; want = {'blade': 4.0, 'champion': 5.2}.get(kind)
    z = rig.J['top'].z
    print('HEADTOP %-16s %-8s top of head %.2f%s' % (name, kind, z, '' if want is None else ('   (wanted %.1f +- 0.2: %s)' % (want, 'OK' if abs(z - want) <= .2 else 'OUT'))), flush=True)
