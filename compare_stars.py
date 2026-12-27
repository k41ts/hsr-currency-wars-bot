"""Old and new buying rules in the simulator, same seeds: python compare_stars.py MATCHES FIRST_SEED"""
import json, statistics as st, sys
import sim
from units import UNITS
CORE = ("Dan Heng Imbibitor Lunae", "Jingliu", "Blade")
def stars(self): return dict(self.star)
sim.Game.stars = property(stars)
_strength = sim.Game.strength
def strength(self):
    for n in CORE:
        self.counts["* " + n] = max((self.star[k] for k in self.fielded() if self.board[k] == n), default=0)
    return _strength(self)
sim.Game.strength = strength
if __name__ == "__main__":
    n, first = int(sys.argv[1]), int(sys.argv[2]); base = json.load(open("config.json", encoding="utf-8"))
    runs = {"before": ({}, "old2/brain_before_stars.py")}
    for node in ([1, 1], [2, 1], [9, 9]):
        runs[f"now, only comp from {node}"] = (dict(only_comp_from=node), None)
    jobs = [({**base, **change}, first + s, sim.NEED, None, path) for change, path in runs.values() for s in range(n)]
    out = sim.play_many(jobs)
    for i, name in enumerate(runs):
        R = out[i * n:(i + 1) * n]; rate = lambda k: 100 * st.mean(bool(x[k]) for x in R)
        half = 196 * (st.mean(x["both"] for x in R) * (1 - st.mean(x["both"] for x in R)) / n) ** .5
        print(f"{name:32} both {rate('both'):5.1f}% +-{half:.1f}  won {rate('alive'):5.1f}%  level {st.mean(x['level'] for x in R):.1f}  team stars "
              f"{st.mean(x['stars'] for x in R):.2f}  core stars " + " ".join(f"{st.mean(x['* ' + c] for x in R):.2f}" for c in CORE)
              + f"  outside {st.mean(x['outside'] for x in R):.2f} hp {st.mean(x['hp'] for x in R):.0f}"
              + f"  core at 2+ {100 * st.mean(sum(x['* ' + c] >= 2 for c in CORE) / 3 for x in R):.0f}%")
