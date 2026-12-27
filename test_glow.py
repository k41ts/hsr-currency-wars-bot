"""After a drag the bond glow can hide a portrait: the bot reads again and does not swap the character away."""
import json, pathlib
import bot, brain, reader
cfg = json.load(open("config.json", encoding="utf-8")); F = bot.Faces(pathlib.Path("faces.npz"))
view = lambda f: bot.View(reader.load(f), F)
b = brain.Brain({**cfg, "goals": {"Lima Petinggi Cloud": 5, "Armada Xianzhou": 4}})
before, glow = view("fixtures/live_glow_before.jpg"), view("fixtures/live_glow.jpg")
assert "Yunli" in before.names.values() and "Yunli" not in glow.names.values()
a = b.on_board(before); assert a[0]["action"] == "drag", a
assert all(b.on_board(glow) == [] for _ in range(6)), "acted on a covered portrait"
assert b.on_board(glow), "never waits for ever"
b = brain.Brain({**cfg, "goals": {"Lima Petinggi Cloud": 5, "Armada Xianzhou": 4}})
b.on_board(before); b.on_board(glow)
after = view("fixtures/live_glow_other.jpg")  # clear again: the same characters as before the drag
print(b.on_board(after)); assert b.rereads == 0
print("glow ok")
