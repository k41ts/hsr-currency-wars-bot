"""Open the game's own equipment advice for every character on the board and save the pictures."""
import json, re, sys, time
from pathlib import Path
import reader as r
import bot
from PIL import Image
import mss
from recorder import game_region

def shot():
    region = game_region()
    if region is None: raise SystemExit("game not in front")
    with mss.mss() as s:
        g = s.grab(region)
        return r.load(Image.frombytes("RGB", g.size, g.rgb))
def go(x, y, wait): 
    a = bot.send({"action": "click", "x": round(x,3), "y": round(y,3), "wait": wait}, False)
    if not a.startswith("OK"): raise SystemExit(a)
    time.sleep(wait)

def close():
    for _ in range(4):
        im = shot()
        if r.classify(im) == "board" and not any("rekomendasi" in l[0] for l in r.lines_of(im)): return im
        go(0.27, 0.715, 0.5)
    return im
im = close()
if r.classify(im) != "board": raise SystemExit("not on the board: " + r.classify(im))
v = bot.View(im, bot.Faces(Path("faces.npz")))
done = set()
for slot, name in sorted(v.names.items(), key=lambda k: k[0][0] == "bench"):
    if not name or name in done or Path(f"recs/{name}.png").exists(): continue
    done.add(name); u = v.filled[slot]
    go(u["x"], u["y"], 1.1)
    card = shot(); hit = [(0.776, 0.73)] if any("detail" in l[0] and l[1] > 0.7 for l in r.lines_of(card)) else []
    if not hit: card.save("recs_debug.png"); print("no button", name, [l[0] for l in r.lines_of(card) if l[1]>.7][:12]); close(); continue
    go(*hit[0], 1.0)
    im = shot(); im.save(f"recs/{name}.png"); print("saved", name, slot, hit[0])
    close()
