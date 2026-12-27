"""A strategy that is paid with the HP of the team is never chosen, whether its title is known or not."""
import json, pathlib, bot, brain, cards, reader
cfg = json.load(open("config.json", encoding="utf-8")); cfg["goals"] = {"Taman Monster": 7}
v = bot.View(reader.load("fixtures/live_strategy_hp.jpg"), bot.Faces(pathlib.Path("faces.npz")))
assert v.screen == "strategy", v.screen
for table in (cards.STRATEGY, {"kartu lain": 5}):
    s = brain.Brain(cfg).card_scores(v, (0.24, 0.5, 0.76), (0.41, 0.48), 0.75, table); print(s)
    assert s[0.5] == 0 and min(s[0.24], s[0.76]) > 0, s
a = brain.Brain(cfg).on_strategy(v); assert a[0]["x"] != 0.5, a
print("hp card ok")
