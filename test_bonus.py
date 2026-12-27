"""The card of the free companion has no sell button; it is recognised in both recordings and closed again."""
import json, pathlib
import bot, brain, reader
F = bot.Faces(pathlib.Path("faces.npz")); cfg = json.load(open("config.json", encoding="utf-8"))
for f in ("fixtures/live_detail_bonus.jpg", "fixtures/live_detail_unread.jpg"):
    v = bot.View(reader.load(f), F); assert v.screen == "detail", (f, v.screen)
    b = brain.Brain(cfg); b.node = (3, 4)
    a = b.decide(v); print(v.detail and v.detail["name"], a); assert (a[0]["x"], a[0]["y"]) == brain.CLOSE_DETAIL
print("bonus ok")
