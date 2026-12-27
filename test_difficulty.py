"""The bot climbs from Besi Hitam 1 to the wanted step and starts only there."""
import json, pathlib, bot, brain, reader
cfg = json.load(open("config.json", encoding="utf-8")); F = bot.Faces(pathlib.Path("faces.npz"))
views = {n: bot.View(reader.load(f"fixtures/live_difficulty_{n}.jpg"), F) for n in range(1, 6)}
for goal in range(1, 6):
    b = brain.Brain({**cfg, "difficulty": goal})
    assert b.on_difficulty(views[5])[0]["ticks"] == -20  # opened somewhere else: go down first
    assert b.on_difficulty(views[2])[0]["ticks"] == -20  # Besi Hitam 2 is not the lowest step
    for n in range(1, goal):
        assert b.on_difficulty(views[n])[0]["ticks"] == 5, (goal, n)
    assert b.on_difficulty(views[goal])[0]["action"] == "click", goal
b = brain.Brain({**cfg, "difficulty": 4}); b.on_difficulty(views[1]); b.step = 4
try: b.on_difficulty(views[3]); raise SystemExit("started on the wrong rank")
except brain.Stop: pass
print("difficulty ok")
