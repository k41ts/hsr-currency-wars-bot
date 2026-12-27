"""Raw bond list lines of recorded boards. Usage: read_steps.py PART PARTS"""
import sys, glob, reader as r
p, n = map(int, sys.argv[1:])
fs = (sorted(glob.glob('shots/*_board.jpg'))[::6] + sorted(glob.glob('fixtures/*.jpg'))[::3])[p::n]
for f in fs:
    im = r.load(f)
    if r.in_battle(im): continue
    L = [(t, y, raw) for t, x, y, raw in r.lines_of(im) if x < .17 and .19 < y < .76]
    for t, y, raw in L:
        near = [q for a, b, q in L if 0 < b - y < .036]
        if near and any(c.isalpha() for c in t): print(t, '=>', near[0])
