"""Last round: free one bench place, then refresh the shop until a wanted character appears and buy it.

Usage: python find_unit.py "Jing Yuan" "Hanya" DRIVER_FOLDER   (the second name is the spare bench copy to sell)
"""
import json, os, subprocess, sys, pathlib
import bot, reader
want, spare, folder = sys.argv[1:4]
os.environ["PYTHONPATH"] = str(pathlib.Path(folder) / "libs")
OUT = os.path.join(os.environ.get("SHOT_DIR", "."), "find.png")
F = bot.Faces()
def act(*cmds, settle=0.9):
    subprocess.run([sys.executable, str(pathlib.Path(folder) / "act.py"), OUT, "--width", "2560", "--settle", str(settle),
                    *[json.dumps(dict(action="click", x=x, y=y)) for x, y in cmds]], check=True, stdout=subprocess.DEVNULL)
    return bot.View(reader.load(OUT), F)
v = act()
if v.screen == "detail":
    v = act((0.5, 0.71))
assert v.screen == "board", v.screen
slot = next(s for s, n in v.names.items() if s[0] == "bench" and n == spare)
v = act((v.filled[slot]["x"], v.filled[slot]["y"]))
assert v.screen == "detail" and v.detail["name"] == spare, (v.screen, v.detail)
v = act((0.93, 0.813), settle=1.2)
v = act((0.845, 0.86), settle=1.2)
for turn in range(16):
    if v.screen != "shop":
        v = act(settle=0.8)
    assert v.screen == "shop", v.screen
    names = [c and c["name"] for c in v.cards]
    print(v.coins, names, flush=True)
    hit = next((c for c in v.cards if c and c["name"] == want), None)
    if hit:
        v = act((hit["x"], 0.15)); print("BOUGHT", v.coins); break
    if v.coins is None or v.coins < 3:
        print("out of coins"); break
    v = act((0.842, 0.44), settle=0.7)
v = act((0.845, 0.86), settle=1.2)
print(v.screen, v.names)
