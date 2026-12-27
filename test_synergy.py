"""The bot must know what characters and bonds do."""
import json, synergy as S
from units import UNITS, KEY, rows
import brain
J5A6 = {"Black Swan", "Evernight", "Sparkle", "The Dahlia", "Acheron", "Welt", "Lingsha", "The Herta", "Cipher", "Mortenax Blade"}
assert not S.idle(J5A6)
assert S.reached(KEY["T"], 2) == 0 and S.reached(KEY["S"], 2) == 0          # these bonds start at three members
assert S.reached(KEY["G"], 1) == 1 and S.reached(KEY["G"], 3) == 0            # one member or a full band
dot = {"Kafka", "Serval", "Hysilens", "Black Swan"}
aoe = {"Acheron", "The Herta", "Mortenax Blade", "Cipher"}
gain = lambda team, n: S.power(team | {n}) / S.power(team)
assert gain(dot, "Jiaoqiu") > gain(aoe, "Jiaoqiu")                             # DoT support belongs in a DoT team
assert gain({"Boothill", "Firefly", "Rappa"}, "Fugue") > gain(aoe, "Fugue")    # Break support in a Break team
where = S.place(J5A6)
assert all(where[n] == "on" for n in J5A6 if rows(n) == ("on",))               # they do nothing in the back row
goals = {"Jalinan Dunia Mimpi": 5, "AoE ATK": 6}
owned = frozenset(J5A6 | {"Hysilens", "Boothill", "Pearl"})
assert set(brain.best_team(owned, 10, frozenset(), 8, tuple(goals.items()))) == J5A6
brain.rank_carries(goals)
assert brain.carry_rank("Acheron") == 0 and brain.carry_rank("Sparkle") > brain.carry_rank("Evernight")
print("synergy ok")
