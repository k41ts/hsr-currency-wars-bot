"""Look for better settings of the bot in the simulator. Nothing here touches the game or config.json.

1. Screening: many settings, 50 matches each, the same seeds for all.
2. Selection: the best ones and the current config.json, 500 matches each on new seeds.
3. Check: the winner against config.json on 500 more new seeds. Only this step gives unbiased numbers, because the
   winner of step 2 was also the luckiest one there.
Usage: python tune.py [--settings 240] [--out tune_result.json]
       python tune.py --brain changed_brain.py     test a changed copy of brain.py with the current config.json
       python tune.py --search-with changed.py     steps 1-3 with a changed copy of brain.py
       python tune.py --missions screen --out s.json     every combination of mission bonds that fits in a team
       python tune.py --missions confirm --input s.json  the best of them on new seeds
"""
import argparse
import collections
import concurrent.futures
import copy
import itertools
import json
import math
import os
import random
import statistics as st
import sys
import time

import sim
from units import KEY, UNITS, rows

SCREEN, SELECT, CHECK = range(1_000, 1_050), range(100_000, 100_500), range(200_000, 200_500)
CURRENT = json.loads((sim.HERE / "config.json").read_text(encoding="utf-8"))
L, C = KEY["L"], KEY["C"]
CHOICES = {
    "search_from_level": [7, 8, 9, 10, 99],
    "max_refresh": [{"1": 0, "2": a, "3": b} for a, b in ((0, 20), (4, 12), (10, 20), (10, 40), (20, 40), (40, 40))],
    "level_goal": [{"1": a, "2": b, "3": c} for a, b, c in ((7, 9, 10), (7, 8, 10), (7, 8, 9), (6, 8, 10), (8, 9, 10))],
    "level_up_rush": [0, 8, 12],
    "goals": [{L: 5, C: 4}, {L: 5, C: 5}, {L: 5, C: 4, KEY["c"]: 4}, {L: 5, C: 4, KEY["h"]: 2}],
}


# bonds of the open missions, with the members needed
MISSIONS = [("L", 5), ("I", 5), ("I", 7), ("T", 5), ("T", 7), ("X", 4), ("X", 6), ("M", 6), ("P", 4), ("P", 6),
            ("R", 5), ("G", 4), ("h", 4), ("h", 6), ("s", 3)]
MISSION_SCREEN, MISSION_CHECK = range(1_000_000, 1_000_060), range(1_100_000, 1_100_400)


def allowed(config):
    """How much to save is the owner's decision: the search never changes what config.json says about it."""
    return (config["save_tiers"] == CURRENT["save_tiers"] and config["spend_all_from"] == CURRENT["spend_all_from"]
            and config["level_up_rush"] <= 12)


def change(**values):
    config = copy.deepcopy(CURRENT)
    config.update(copy.deepcopy(values))
    return config


def candidates(number, seed=0):
    """The current settings, every change of a single value, then random combinations."""
    found = [CURRENT] + [change(**{k: v}) for k, options in CHOICES.items() for v in options]
    rest = [change(**dict(zip(CHOICES, values))) for values in itertools.product(*CHOICES.values())]
    random.Random(seed).shuffle(rest)
    unique = {}
    for config in found + rest:
        unique.setdefault(json.dumps(config, sort_keys=True), config)
    return [c for c in unique.values() if allowed(c)][:max(number, 1)]


def interval(hits, n, z=1.96):
    """95% range of a share (Wilson)."""
    p, d = hits / n, 1 + z * z / n
    middle, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, middle - half), min(1.0, middle + half)


def summary(results):
    n = len(results)
    share = lambda key: (sum(bool(x[key]) for x in results) / n, *interval(sum(bool(x[key]) for x in results), n))
    mean = lambda key: st.mean(x.get(key, 0) for x in results)
    spread = 1.96 * st.stdev(x["outside"] for x in results) / math.sqrt(n) if n > 1 else 0
    return {"matches": n, "both": share("both"), "cloud": share("ok " + L), "counter": share("ok " + C),
            "cloud members": mean(L), "counter members": mean(C), "outside": (mean("outside"), spread),
            "level": mean("level"), "hp": mean("hp"), "alive": share("alive"), "stars": mean("stars"), "core stars": mean("core stars"),
            "refreshes": mean("refreshes"), "coins left": mean("coins")}


def difference(new, old, key="both"):
    """Paired difference of a share or a mean over the same seeds, with its 95% range."""
    assert [x["seed"] for x in new] == [x["seed"] for x in old]
    d = [float(a[key]) - float(b[key]) for a, b in zip(new, old)]
    half = 1.96 * st.stdev(d) / math.sqrt(len(d))
    return st.mean(d), st.mean(d) - half, st.mean(d) + half


def order(results):
    """Settings are ranked by the main aim, then by members of both bonds, then by few outsiders."""
    s = summary(results)
    return s["both"][0], s["cloud members"] + s["counter members"], -s["outside"][0]


def run(configs, seeds, pool, **options):
    need, brain = options.get("need", sim.NEED), options.get("brain")
    flat = sim.play_many([(c, seed, need, None, brain) for c in configs for seed in seeds], pool)
    return [flat[i * len(seeds):(i + 1) * len(seeds)] for i in range(len(configs))]


def short(config):
    m, g = config["max_refresh"], config["level_goal"]
    return (f"search>={config['search_from_level']} refresh {m['1']}/{m['2']}/{m['3']} level {g['1']}/{g['2']}/{g['3']} "
            f"rush {config['level_up_rush']} goals " + "+".join(f"{v} {k}" for k, v in config["goals"].items()))


def line(s):
    p = lambda v: f"{100 * v[0]:5.1f}% ({100 * v[1]:.1f}-{100 * v[2]:.1f})"
    return (f"both {p(s['both'])} cloud {p(s['cloud'])} counter {p(s['counter'])} outside {s['outside'][0]:.2f}"
            f"+-{s['outside'][1]:.2f} won {100 * s['alive'][0]:.1f}% hp {s['hp']:.0f} level {s['level']:.2f} "
            f"stars {s['stars']:.2f} core stars {s['core stars']:.2f} refreshes {s['refreshes']:.1f}")


def smallest_team(goals):
    """(size, cost, members) of the smallest team that fills all goals, or None when more than ten are needed."""
    best = None
    members = lambda bond: [n for n in UNITS if KEY[bond] in UNITS[n][1] and n not in sim.NOT_IN_SHOP]
    for pick in itertools.product(*[list(itertools.combinations(members(b), need)) for b, need in goals]):
        team = frozenset().union(*pick)
        found = len(team), sum(UNITS[n][0] for n in team), sorted(team)
        if len(team) <= 10 and sum(rows(n) == ("on",) for n in team) <= 4 and (best is None or found < best):
            best = found
    return best


def mission_plans():
    """Every single goal, pair and triple of different bonds that fits in a team, with its smallest team."""
    for count in (1, 2, 3):
        for goals in itertools.combinations(MISSIONS, count):
            if len({b for b, _ in goals}) == count and (team := smallest_team(goals)):
                yield goals, team


def mission_config(goals, levels, savings=None):
    return change(goals={KEY[b]: need for b, need in goals}, level_goal=dict(zip("123", levels)),
                  save_tiers=CURRENT["save_tiers"] if savings is None else [savings])


def mission_row(goals, results):
    """Shares of matches that were not lost and ended with the bonds; the dealers are the best ranked ones fielded."""
    n, module = len(results), sim.brain_module(None)
    module.rank_carries({KEY[b]: need for b, need in goals})
    done = lambda x, b, need: x["alive"] and x["bonds"].get(KEY[b], 0) >= need
    share = lambda hits: (hits / n, *interval(hits, n))
    dealers = collections.Counter(d for x in results for d in sorted(x["team"], key=lambda m: (module.carry_rank(m), m))[:3])
    return {"goals": goals, "all": share(sum(all(done(x, *g) for g in goals) for x in results)),
            "each": [share(sum(done(x, *g) for x in results)) for g in goals],
            "missions": {f"{b}{need}": share(sum(done(x, b, need) for x in results)) for b, need in MISSIONS},
            "won": share(sum(x["alive"] for x in results)), "hp": st.mean(x["hp"] for x in results),
            "level": st.mean(x["level"] for x in results), "stars": st.mean(x["stars"] for x in results),
            "dealers": [(name, hits / n) for name, hits in dealers.most_common(4)]}


def missions(step, source, out, savings=None):
    def show(row, size, levels, need):
        p = lambda v: f"{100 * v[0]:.0f}% ({100 * v[1]:.0f}-{100 * v[2]:.0f})"
        print("+".join(f"{b}{k}" for b, k in row["goals"]), f"need {need} team {size} levels {levels} all {p(row['all'])}",
              "each", " ".join(p(v) for v in row["each"]), f"won {p(row['won'])} hp {row['hp']:.0f} level {row['level']:.1f}",
              ", ".join(f"{d} {100 * v:.0f}%" for d, v in row["dealers"]), flush=True)
    report = []
    with concurrent.futures.ProcessPoolExecutor(sim.WORKERS, initializer=sim.step_aside) as pool:
        if step == "screen":
            jobs = [(goals, team, levels) for goals, team in mission_plans()
                    for levels in ((7, 8, 9), (7, 8, 10), (7, 9, 10)) if levels[2] >= team[0]]
            found = run([mission_config(g, l, savings) for g, _, l in jobs], MISSION_SCREEN, pool)
            best = {}
            for (goals, team, levels), results in zip(jobs, found):
                row = {**mission_row(goals, results), "team": team, "levels": levels}
                if goals not in best or row["all"][0] > best[goals]["all"][0]:
                    best[goals] = row
            report = sorted(best.values(), key=lambda row: -row["all"][0])
            for row in report:
                show(row, row["team"][0], row["levels"], sim.NEED)
        else:
            with open(source, encoding="utf-8") as f:
                chosen = json.load(f)
            for need in (sim.NEED, 1.0):
                found = run([mission_config(c["goals"], c["levels"], savings) for c in chosen], MISSION_CHECK, pool, need=need)
                for c, results in zip(chosen, found):
                    report.append({**mission_row(c["goals"], results), "team": c["team"], "levels": c["levels"], "need": need})
                    show(report[-1], c["team"][0], c["levels"], need)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--settings", type=int, default=240)
    parser.add_argument("--finalists", type=int, default=8)
    parser.add_argument("--out", help="also write the numbers to this file")
    parser.add_argument("--brain", help="only compare this changed copy of brain.py with the real one")
    parser.add_argument("--search-with", help="look for settings with this changed copy of brain.py")
    parser.add_argument("--missions", choices=["screen", "confirm"], help="which bonds to play for the open missions")
    parser.add_argument("--input", help="plans for --missions confirm")
    parser.add_argument("--savings", type=int, help="coins to save in the mission matches instead of config.json's value")
    args = parser.parse_args()
    if args.missions:
        return missions(args.missions, args.input, args.out, args.savings)
    brain = args.search_with and os.path.abspath(args.search_with)
    start, report = time.time(), {}
    if args.brain:
        with concurrent.futures.ProcessPoolExecutor(sim.WORKERS, initializer=sim.step_aside) as pool:
            for need in (sim.NEED, 0, 1.0, 1.5):
                old = run([CURRENT], CHECK, pool, need=need)[0]
                new = run([CURRENT], CHECK, pool, need=need, brain=os.path.abspath(args.brain))[0]
                d = difference(new, old)
                print(f"needed strength {need}\n   current ", line(summary(old)), "\n   changed ", line(summary(new)))
                print(f"   difference {100 * d[0]:+.1f} points (95%: {100 * d[1]:+.1f} to {100 * d[2]:+.1f})", flush=True)
        return
    with concurrent.futures.ProcessPoolExecutor(sim.WORKERS, initializer=sim.step_aside) as pool:
        configs = candidates(args.settings)
        screened = sorted(zip(configs, run(configs, SCREEN, pool, brain=brain)), key=lambda x: order(x[1]), reverse=True)
        print(f"screening: {len(configs)} settings x {len(SCREEN)} matches, {time.time() - start:.0f} s", flush=True)
        for config, results in screened[:args.finalists]:
            print("  ", line(summary(results)), "|", short(config))
        report["screening"] = [(c, summary(x)) for c, x in screened]
        final = [c for c, _ in screened if c != CURRENT][:args.finalists] + [CURRENT]
        selected = list(zip(final, run(final, SELECT, pool, brain=brain)))
        print(f"selection: {len(final)} settings x {len(SELECT)} new matches, {time.time() - start:.0f} s", flush=True)
        for config, results in sorted(selected, key=lambda x: order(x[1]), reverse=True):
            print("  ", line(summary(results)), "| CURRENT" if config == CURRENT else "| " + short(config))
        report["selection"] = [(c, summary(x)) for c, x in selected]
        best = max(selected, key=lambda x: order(x[1]))[0]
        new, old = run([best, CURRENT], CHECK, pool, brain=brain)
        d = difference(new, old)
        print(f"check on {len(CHECK)} other new matches, {time.time() - start:.0f} s")
        print("   current ", line(summary(old)))
        print("   proposed", line(summary(new)), "|", short(best))
        print(f"   difference {100 * d[0]:+.1f} points (95%: {100 * d[1]:+.1f} to {100 * d[2]:+.1f})",
              "PROVEN" if d[1] > 0 else "NOT PROVEN, inside the uncertainty")
        report["check"] = {"config": best, "proposed": summary(new), "current": summary(old), "difference": d}
        for need in (0, 1.0):  # the strength needed to win is a guess, so look at both ends
            new, old = run([best, CURRENT], CHECK, pool, need=need, brain=brain)
            d = difference(new, old)
            print(f"   needed strength {need}: current {100 * summary(old)['both'][0]:.1f}% proposed "
                  f"{100 * summary(new)['both'][0]:.1f}% difference {100 * d[0]:+.1f} ({100 * d[1]:+.1f} to {100 * d[2]:+.1f})")
            report[f"need {need}"] = {"proposed": summary(new), "current": summary(old), "difference": d}
    print(f"{time.time() - start:.0f} s")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # sets are walked in hash order, so fix it to repeat a run exactly
        import subprocess
        sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
