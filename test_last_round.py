"""The board on which the bot sold Jing Yuan and left seven items unused."""
import json, pathlib
from types import SimpleNamespace as NS
import bot, brain, reader
from units import COMPANION, DAN_HENG, dan_heng
cfg = json.load(open("config.json")); cfg["goals"] = {"Lima Petinggi Cloud": 5, "Serangan Balasan": 4}
v = bot.View(reader.load("fixtures/live_last_round.jpg"), bot.Faces(pathlib.Path("faces.npz")))
assert v.names["on", 3] == DAN_HENG and v.names["off", 6] == COMPANION, v.names
assert len(v.bag) == 7, len(v.bag)
bonds = ["Lima Petinggi Cloud", "Merintis Jalur Perak"]
assert dan_heng(bonds, ["on"]) == DAN_HENG and dan_heng(bonds, ["off"]) == COMPANION
def board(names):
    view = NS(names=names, empty=[], room=False, filled={s: dict(x=0.1 * i, y=0.8) for i, s in enumerate(names)})
    b = brain.Brain(cfg); b.node = (3, 5)
    return b, view
names = dict(v.names); names["bench", 6] = "Jing Yuan"
names = {s: n for s, n in names.items() if n}
b, view = board(names)
assert "Jing Yuan" in b.plan(view), sorted(b.plan(view))
b.spare(view)
assert b.sell != "Jing Yuan" and sum(n == b.sell for n in names.values()) > 1 or not b.wanted(b.sell), b.sell
b, view = board({**{s: n for s, n in names.items() if s[0] != "bench"}, ("bench", 0): "Jing Yuan"})
assert not b.spare(view), "sold the last copy of a comp member"
print("last round ok")
