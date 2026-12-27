"""List recorded menu screens with their words. Usage: scan_menus.py PART PARTS"""
import json, sys, reader as r
part, parts = map(int, sys.argv[1:])
fs = [f for f, k, *_ in json.load(open('replay.json')) if k in ('submenu', 'main', 'odds')]
for f in fs[part::parts]:
    t = ' | '.join(t for t, *_ in r.lines_of(r.load(f.replace('\\', '/'))))
    print(f[-20:], len(t), t[:330], flush=True)
