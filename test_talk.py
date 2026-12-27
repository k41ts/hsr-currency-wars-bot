"""The offer of a visitor is clicked, not what the visitor says; the round is read there and at full size."""
import json, pathlib
from PIL import Image
import bot, brain, reader
F = bot.Faces(pathlib.Path("faces.npz"))
v = bot.View(reader.load("fixtures/live_talk.jpg"), F); assert v.screen == "talk"
b = brain.Brain(json.load(open("config.json", encoding="utf-8")))
ys = [round(b.decide(v)[0]["y"], 3) for _ in range(4)]
print(ys, b.node); assert 0.58 < ys[0] < 0.72 and len(set(ys)) == 4 and b.node == (2, 4)
for w in (1280, 1920, 2560):
    im = reader.load(Image.open("fixtures/live_round_24.jpg").convert("RGB").resize((w, w * 5 // 8), Image.LANCZOS))
    print(w, im.size, reader.node(im, reader.lines_of(im)), reader.node(im, [])); assert reader.node(im, reader.lines_of(im)) == reader.node(im, []) == (2, 4)
print("talk ok")
