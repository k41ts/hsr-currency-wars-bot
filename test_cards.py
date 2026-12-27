"""Cards for another comp are never taken while something else is offered, and free exchanges are used."""
import json, pathlib
import bot, brain, cards, reader
cfg = json.load(open("config.json", encoding="utf-8")); F = bot.Faces(pathlib.Path("faces.npz"))
view = lambda f: bot.View(reader.load(f), F)
xs = (0.24, 0.5, 0.76)
v = view("fixtures/live_strategy.jpg")  # left card is for the bond Energy
b = brain.Brain({**cfg, "goals": {"Lima Petinggi Cloud": 5, "Armada Xianzhou": 4}})
s = b.card_scores(v, xs, (0.44, 0.48), 0.75, cards.STRATEGY); print(s)
assert s[0.24] == 0 and s[0.5] > 0 and s[0.76] > 0
seen = []
for _ in range(5):
    a = b.on_strategy(v)
    if len(a) == 2: break
    assert a[0]["y"] == 0.764; seen.append(round(a[0]["x"], 3))
assert seen[0] == 0.163 and len(seen) == len(set(seen)) <= 3, seen
assert a[0]["x"] != 0.24, "took the card of another comp"
e = brain.Brain({**cfg, "goals": {"Energy": 4}})
assert e.on_strategy(v)[0]["x"] == 0.24, "a card for the goal bond is taken at once"
v = view("fixtures/live_environment_bond.jpg")  # the middle card gives an emblem of Serangan Lanjutan
s = b.card_scores(v, (0.23, 0.5, 0.77), (0.36, 0.395), 0.7, cards.ENVIRONMENT); print(s); assert s[0.5] == 0
assert b.on_environment(v)[0]["x"] != 0.5
v = view("fixtures/live_strategy_bulan.jpg")  # the right card brings members of the goal bond
b = brain.Brain({**cfg, "goals": {"Permainan Bulan Imajinasi": 7, "Perlindungan": 3}})
assert b.on_strategy(v)[0]["x"] == 0.76
assert b.fit("hanya karakter pertama") is None and b.fit("memperoleh 1 hanya") == 0
for f in ("fixtures/live_hack.jpg", "fixtures/live_hack_selected.jpg"):  # Silver Wolf asks for one of two effects
    v = view(f); a = b.decide(v); assert v.screen == "hack" and a[0]["x"] < 0.5 and a[1]["y"] == 0.51, (v.screen, a)
v = view("fixtures/live_strategy_recommended.jpg"); assert v.screen == "strategy", v.screen  # a card says "direkomendasikan"
print("cards ok", b.card_scores(v, xs, (0.44, 0.48), 0.75, cards.STRATEGY))
