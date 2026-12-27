"""A missing member that is too dear: keep the coins, lock the shop, buy it as soon as the coins are there."""
import json, pathlib, bot, brain, reader
from types import SimpleNamespace as NS
cfg = json.load(open("config.json", encoding="utf-8")); cfg["goals"] = {"Taman Monster": 7}
F = bot.Faces(pathlib.Path("faces.npz"))
def fresh():
    b = brain.Brain(cfg); b.node, b.board_seen = (2, 5), True
    b.team = {"Mydei", "Cipher", "Evernight", "Pearl", "Natasha", "Robin", "Sparkle", "The Herta"}
    return b
for shot, name, price in (("live_shop_dear", "Aglaea", 5), ("live_shop_dear2", "Hyacine", 4)):
    v = bot.View(reader.load(f"fixtures/{shot}.jpg"), F)
    assert name in [c and c["name"] for c in v.cards], (name, v.cards)
    b = fresh(); assert b.gap_price() == 5
    a = b.on_shop(v)[0]; assert (a["x"], a["y"]) == brain.LOCK and b.wish == price, a
    locked = NS(coins=v.coins, level=v.level, cards=v.cards, empty=v.empty, exp_missing=None, lock_open=False)
    a = b.on_shop(locked)[0]; assert (a["x"], a["y"]) == brain.SHOP and b.shopped
    b.leave(NS(coins=price, names={("on", 0): "Mydei"}, room=False)); assert b.wish is None and not b.shopped  # back to the shop
    rich = NS(coins=price + 1, level=v.level, cards=v.cards, empty=[("bench", 0, 0.2, 0.8)], exp_missing=None, lock_open=False)
    a = fresh().on_shop(rich)[0]; assert a["y"] == 0.15, a  # bought
# no refresh that would leave too little for the dearest missing member
b = fresh(); a = b.on_shop(NS(coins=6, level=8, cards=[None] * 5, empty=[("bench", 0, 0.2, 0.8)], exp_missing=None, lock_open=True))[0]
assert (a["x"], a["y"]) != brain.REFRESH, a
b = fresh(); a = b.on_shop(NS(coins=7, level=8, cards=[None] * 5, empty=[("bench", 0, 0.2, 0.8)], exp_missing=None, lock_open=True))[0]
assert (a["x"], a["y"]) == brain.REFRESH, a
assert reader.lock_open(reader.load("fixtures/live_shop_dear2.jpg")) and not reader.lock_open(reader.load("fixtures/live_shop_locked.jpg"))
print("dear ok")
