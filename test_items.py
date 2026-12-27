"""Equipment, Plot Armor, weapon box and strategy choices on real screens."""
import json, pathlib
import bot, items, reader as r
from brain import Brain
cfg = json.load(open("config.json")); cfg["goals"] = {"Jalinan Dunia Mimpi": 5, "AoE ATK": 6}; F = bot.Faces(pathlib.Path("faces.npz"))
def view(f): return bot.View(r.load(f), F)
def fresh(node, front=None):
    b = Brain(cfg); b.node = node
    if front: b.front = front
    return b
assert all("?" not in parts for a, _ in items.ADVICE.values() for _, parts in a), "unread recipe"

class V:  # a small board: Evernight and Mortenax in front, Sparkle has free places
    names = {("on", 0): "Evernight", ("on", 1): "Sparkle", ("on", 2): "Mortenax Blade"}
    filled = {s: {"x": 0.387 + 0.075 * s[1], "y": 0.385} for s in names}
def gives(bag, held, node=(2, 1)):
    v = V(); b = fresh(node)
    v.bag = [(0.961, 0.217 + 0.0638 * i, p, None) for i, p in enumerate(bag)]
    v.held = {s: held.get(s[1], []) for s in v.names}
    a = b.equip(v)
    if a and a[0]["x2"] > 0.9:
        return "fuse", {bag[round((a[0][k] - 0.217) / 0.0638)].split()[0] for k in ("y", "y2")}
    return None if not a else (bag[round((a[0]["y"] - 0.217) / 0.0638)].split()[0], round((a[0]["x2"] - 0.387) / 0.075))
S, K, P, D, N = "bintang beruntung", "pisau lipat", "pistol perdamaian", "bor aether", None
assert gives([K], {0: [S]}) == ("pisau", 0)                       # completes Evernight's chainsaw
assert gives([S, K], {0: [N, N, N]})[0] == "fuse"                 # Evernight is full: for Mortenax
assert gives([K, P], {0: [N, N, N]}) == ("fuse", {"pisau", "pistol"})   # his first recipe, combined in the list first
assert gives([P], {}) is None                                     # one lone part waits for a partner
assert gives([P], {}, (3, 1)) is None
assert gives([P], {}, (3, 5)) is not None                         # but not in the last fight
low = items.fusion(r.load("fixtures/live_fuse_low.jpg")); assert low and abs(low[0] - 0.931) < 0.005 and abs(low[1] - 0.665) < 0.01, low
assert items.fusion(r.load("fixtures/live_fuse.jpg")) and view("fixtures/live_fuse.jpg").names
a = fresh((1, 6)).decide(view("fixtures/live_fuse.jpg")); assert len(a) == 1 and abs(a[0]["y"] - 0.282) < 0.012 and a[0]["x"] == 0.949, a
assert gives([K], {0: [S], 1: [K]})[1] == 0                       # never the support first
b = fresh((2, 5), {0: "Evernight", 1: "Sparkle", 2: "Mortenax Blade", 3: "Hysilens"})
b.halo_names = {"Sparkle"}
a = b.decide(view("shots/182110_armor.jpg")); assert (a[0]["x"], a[1]["x"]) == (0.527, 0.22), a   # Pemanen to Mortenax
print("armor ok")
for f in ("shots/175805_box.jpg", "shots/181702_box.jpg"):
    b = fresh((2, 5), {0: "Evernight", 2: "Mortenax Blade"}); b.held = {("on", 0): [S]}
    v = view(f); print(f[6:12], "box ->", b.decide(v)[0]["x"], {p.split()[0]: b.need(p) for p in items.PARTS})
import glob
for f in sorted(glob.glob("shots/*_strategy.jpg")) + sorted(glob.glob("shots/*_environment.jpg")) + sorted(glob.glob("shots/*_supply.jpg")):
    b = fresh((2, 1), {0: "Evernight", 2: "Mortenax Blade"}); print(f[6:-4], b.decide(view(f))[0]["x"])
v = view(sorted(glob.glob("shots/*_board.jpg"))[-1]); b = fresh((3, 1)); print("live board equip:", b.equip(v), b.front)
import glob as g
for f in g.glob("shots/*_market.jpg") + ["fixtures/n111.jpg", "fixtures/n124.jpg", "captures/170128_0415.jpg", "captures/170345_0435.jpg"]:
    b = fresh((3, 3), {0: "Evernight"})
    for _ in range(4):
        a = b.decide(view(f)); assert all(not (0.54 < c["x"] < 0.7 and c["y"] < 0.45) for c in a), ("pays with HP", f, a)
print("market ok")
# the finished item from the list goes to a member of the comp the game advises it for, the lone part stays
cfg["goals"] = {"Permainan Bulan Imajinasi": 7, "Perlindungan": 3}
v = view("fixtures/live_fused.jpg"); b = fresh((1, 6)); a = b.equip(v)
to = [n for slot, n in v.names.items() if abs(v.filled[slot]["x"] - a[0]["x2"]) < 0.01 and abs(v.filled[slot]["y"] - a[0]["y2"]) < 0.01]
assert round(a[0]["y"], 3) == 0.281 and to[0] in ("Fu Xuan", "Pearl"), (a, to); print("finished item ->", to[0])
# no item lies idle: the glasses go to Silver Wolf, the drill to a fighter, the gem stays, two parts are combined
v = view("fixtures/live_idle_items.jpg"); b = fresh((3, 3)); seen = []
print([items.special(p) for *_, n, p in v.bag if n is None])
assert [items.special(p) for *_, n, p in v.bag if n is None][-2:] == ["berlian biru", "kacamata hitam keren"]
while True:
    a = b.equip(v)
    if not a: break
    to = [n for s, n in v.names.items() if abs(v.filled[s]["x"] - a[0]["x2"]) < .01 and abs(v.filled[s]["y"] - a[0]["y2"]) < .01]
    seen.append((round(a[0]["y"], 2), to[0] if to else "fuse"))
print(seen)
assert seen[0] == (0.6, "Silver Wolf LV.999") and all(y != 0.54 for y, _ in seen) and any(t == "fuse" for _, t in seen)
b = fresh((3, 4)); v = view("fixtures/live_item_card.jpg")  # an item card left open looks like an orb
b.decide(v); a = b.decide(v); assert (a[0]["x"], a[0]["y"]) == (0.5, 0.71), a
found = [(n, items.special(p)) for *_, n, p in view("fixtures/live_red_gem.jpg").bag]; print(found)
assert found[-1] == (None, "berlian merah") and not any(s for n, s in found[:-1] if n is None), found
print("items ok")
