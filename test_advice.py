"""The game's advice is read before items are given away, and nothing else is equipped."""
import json, pathlib, tempfile
import bot, brain, items, reader
cfg = json.load(open("config.json")); cfg["goals"] = {"Lima Petinggi Cloud": 5, "Serangan Balasan": 4}
F = bot.Faces(pathlib.Path("faces.npz"))
xy = lambda a: (a[0]["x"], a[0]["y"])
# every recorded panel is recognised and gives the same recipes when it is recorded again
for name in list(items.ADVICE):
    v = bot.View(reader.load(f"recs/{name}.png"), F)
    assert v.screen == "detail" and items.advice_shown(v.lines), (name, v.screen)
    old = [p for _, p in items.ADVICE[name][0]]
    with tempfile.TemporaryDirectory() as folder:
        assert items.record(name, v.image, pathlib.Path(folder)), name
    assert [p for _, p in items.ADVICE[name][0]] == old
# the last round: Blade and the others have no advice yet, so the bot asks for the best damage dealer first
v = bot.View(reader.load("fixtures/live_last_round.jpg"), F)
for n in v.names.values(): items.ADVICE.pop(n, None)  # as before that match, when none was recorded
b = brain.Brain(cfg); b.node = (3, 3)
a = b.study(v)
assert b.studying == brain.DAN_HENG if hasattr(brain, "DAN_HENG") else b.studying == "Dan Heng Imbibitor Lunae", b.studying
assert b.pending == ("on", 3) and xy(a) == (v.filled["on", 3]["x"], v.filled["on", 3]["y"])
# card open -> press the advice button -> panel open -> record and close
class Card:
    lines, image, detail = [], None, {"name": "Dan Heng Imbibitor Lunae"}
    def learn(self, slot, name): pass
assert xy(b.on_detail(Card())) == brain.ADVICE_BUTTON
b.pending, b.studying = ("off", 0), "Black Swan"
panel = bot.View(reader.load("recs/Black Swan.png"), F); real, items.record = items.record, lambda n, i: seen.append(n)
seen = []; assert xy(b.on_detail(panel)) == brain.CLOSE_ADVICE and seen == ["Black Swan"] and b.studying is None
items.record = real
# without advice nothing is equipped in stage 1; later an unused item is worse than one that fits less well
known = {n for n in v.names.values() if n in items.ADVICE}
assert not known, known
b = brain.Brain(cfg); b.node = (1, 3); assert b.equip(v) == []
b = brain.Brain(cfg); b.node = (3, 5); assert b.equip(v)
# every character is asked at most twice, so a card without advice cannot stop the match
b = brain.Brain(cfg); n = 0
while b.study(v): n += 1; assert n < 40
print("advice ok, look-ups at most", n)
b = brain.Brain(cfg)  # started while the panel was open: close it beside the panel
assert xy(b.on_detail(panel)) == brain.CLOSE_ADVICE
print("open panel ok")
class StandIn:  # Evanescia only fills a place, Feixiao belongs to the comp
    names = {("on", 0): "Evanescia", ("on", 1): "Feixiao"}
    filled = {s: {"x": 0.387 + 0.075 * s[1], "y": 0.385} for s in names}
    held = {s: [] for s in names}
    bag = [(0.961, 0.217 + 0.0638 * i, p, None) for i, p in enumerate(items.PARTS)]
b = brain.Brain({**cfg, "goals": {"Lima Petinggi Cloud": 5, "Armada Xianzhou": 4}}); b.node = (3, 5)
a = b.equip(StandIn()); assert a and a[0]["x2"] == 0.961, a  # combined in the list first
StandIn.names = {("on", 0): "Evanescia"}; assert b.equip(StandIn()) == [] and b.study(StandIn()) == []
print("items only for the comp ok")
