"""Coins: nothing is spent before the board was read, and EXP never eats the savings."""
import json
from types import SimpleNamespace as NS
import brain
config = json.load(open("config.json"))
live = {**config, "fill_first_until": [1, 1]}  # the saving rule alone, without the rule for empty places
cfg = {**live, "save_tiers": [20]}  # the saving rule itself still works when it is switched on
def shop(b, coins, level=6, missing=36):
    return b.on_shop(NS(coins=coins, level=level, cards=[], empty=[("bench", i) for i in range(9)], exp_missing=missing))[0]
b = brain.Brain(cfg)
assert (shop(b, 26)["x"], shop(b, 26)["y"]) == brain.SHOP, "spent before the board was seen"
b.board_seen, b.node, b.team = True, (1, 5), {"Evernight"}
assert (shop(b, 26)["x"], shop(b, 26)["y"]) == brain.EXP
assert (shop(b, 22)["x"], shop(b, 22)["y"]) == brain.SHOP, "EXP bought from the savings"
assert (shop(b, 14, missing=4)["x"], shop(b, 14, missing=4)["y"]) == brain.EXP, "nearly levelling up"
# no interest was found in the recordings, so the live settings save nothing (user's decision of 2026-12-27)
b = brain.Brain(live); b.board_seen, b.node, b.team = True, (1, 5), {"Evernight"}
assert b.reserve(26, 1, characters=False) == b.reserve(3, 1, characters=False) == 0
assert (shop(b, 22)["x"], shop(b, 22)["y"]) == brain.EXP, "still saving"
# in stage 1 the places are filled before EXP is bought (user's rule of 2026-12-27)
b = brain.Brain(config); b.board_seen, b.node, b.team = True, (1, 1), {"Feixiao"}
assert (shop(b, 9, level=4)["x"], shop(b, 9, level=4)["y"]) == brain.SHOP, "EXP bought with empty places"
b = brain.Brain(config); b.board_seen, b.node, b.team = True, (1, 5), {"Feixiao", "Yunli", "Blade", "Jingliu"}
assert (shop(b, 9, level=4)["x"], shop(b, 9, level=4)["y"]) == brain.EXP, "a full team may level up"
print("saving ok")
