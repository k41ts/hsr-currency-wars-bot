"""A Plot Armor that sends its wearer away ("Menyendiri") is not chosen."""
import json, pathlib, bot, brain, reader
cfg = json.load(open("config.json", encoding="utf-8")); cfg["goals"] = {"Taman Monster": 7}
v = bot.View(reader.load("fixtures/live_armor_leaves.jpg"), bot.Faces(pathlib.Path("faces.npz")))
assert v.screen == "armor", v.screen
b = brain.Brain(cfg); b.front = {0: "Robin", 1: "Sparkle", 2: "Hysilens", 3: "Mydei"}
a = b.on_armor(v); print(a)
assert a[1]["x"] == 0.22, a
v = bot.View(reader.load("fixtures/live_armor_filler.jpg"), v.faces)  # Mydei is the only comp member in front
b = brain.Brain(cfg); b.front = {0: "Robin", 1: "Sparkle", 2: "The Herta", 3: "Mydei"}
a = b.on_armor(v); print(a); assert a[0]["x"] == 0.581, a
print("armor ok")
