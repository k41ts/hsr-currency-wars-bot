"""Find a strategy of the in-game guide by words of its title and press "Terapkan Strategi"."""
import subprocess, sys, reader as r
words, out = sys.argv[1].split(","), sys.argv[2]
def act(*c): subprocess.run([sys.executable, "act.py", out, "--settle", "1.2", *c], check=True, stdout=subprocess.DEVNULL)
act('{"action":"click","x":0.086,"y":0.167}')
for _ in range(12):
    L = r.lines_of(r.load(out))
    row = [y for t, x, y, raw in L if all(w in t for w in words) and 0.2 < y < 0.72]
    if row:
        b = [(x, yy) for t, x, yy, _ in L if t.startswith(("terapkan", "strategi")) and x > 0.88 and 0.05 < yy - row[0] < 0.14]
        print("row", row, "button", b)
        if b:
            act('{"action":"click","x":%.3f,"y":%.3f}' % (b[0][0], b[0][1])); print("applied"); break
    act('{"action":"scroll","x":0.45,"y":0.55,"ticks":-5,"wait":0.3}')
