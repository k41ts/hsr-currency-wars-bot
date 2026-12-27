"""A character with an hourglass cannot be fielded: somebody else fills the free place."""
import json, pathlib, bot, brain, reader
cfg = json.load(open("config.json", encoding="utf-8")); cfg["goals"] = {"Taman Monster": 7}
v = bot.View(reader.load("fixtures/live_locked_unit.jpg"), bot.Faces(pathlib.Path("faces.npz")))
assert v.waiting == {("bench", 4)} and v.names[("bench", 4)] == "Hysilens", v.waiting
b = brain.Brain(cfg); b.node = (1, 6); b.sweeps = 9
a = b.on_board(v); print(a, b.team)
assert "Hysilens" not in b.team and len(b.plan(v)) == 7
assert a[0]["action"] == "drag" and abs(a[0]["x"] - 0.488) > 0.03, a
print("locked ok")
