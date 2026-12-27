"""With a full team an outsider makes room for a comp member on the bench, also from the other row."""
import json, pathlib
import bot, brain, reader
v = bot.View(reader.load("fixtures/live_member_on_bench.jpg"), bot.Faces(pathlib.Path("faces.npz")))
b = brain.Brain({**json.load(open("config.json", encoding="utf-8")), "goals": {"Permainan Bulan Imajinasi": 7, "Perlindungan": 3}})
b.node = (1, 5)
assert v.names[("bench", 1)] == "Fu Xuan" and not v.room
a = b.arrange(v)
assert a and round(a[0]["x"], 3) == 0.612 and a[0]["y2"] > 0.8, a  # Jing Yuan goes to the bench
print("waiting ok")
