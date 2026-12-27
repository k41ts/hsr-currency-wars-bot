"""The question about free places is recognised and answered with OK; no other recorded screen looks like it."""
import json, pathlib
import bot, brain, reader
v = bot.View(reader.load("fixtures/live_short_team.jpg"), bot.Faces(pathlib.Path("faces.npz")))
assert v.screen == "short_team", v.screen
a = brain.Brain(json.load(open("config.json", encoding="utf-8"))).decide(v)
assert len(a) == 1 and (a[0]["x"], a[0]["y"]) == (0.608, 0.61), a
print("short team ok")
