"""Offline simulator of a Currency Wars match (Overclock, lowest difficulty). It plays the unchanged Brain of brain.py.

Every constant is marked:
  MEASURED  read from the screenshots and logs of three recorded matches (HUMAN = captures/ 16:31-17:09,
            BOT1 = shots/ 17:44-18:41, BOT2 = shots/ 12:48-13:31)
  SAMPLED   the lists hold what those matches showed; a simulated match draws from them. Very few samples.
  GUESS     never seen; see HASIL.md for how much each one matters

Usage: python sim.py [--matches 200]     compare the simulator with the recordings
"""
import argparse
import collections
import concurrent.futures
import functools
import importlib.util
import itertools
import os
import random
import statistics as st
import sys
from pathlib import Path

import brain as bot_brain
import reader as r
import synergy
from brain import EXP, FIGHT, REFRESH, SELL, SHOP
from units import KEY, UNITS, rows

HERE = Path(__file__).parent
WORKERS = max(1, (os.cpu_count() or 4) - 4)  # leave room for the game and the live bot
MAIN = {KEY["L"]: 5, KEY["C"]: 4}  # what the matches are judged by, whatever goals a setting uses
CORE = ("Dan Heng Imbibitor Lunae", "Jingliu", "Blade")  # the main damage dealers, reported with their stars

# The brain asks for the same teams again and again. Remembering the answers changes nothing but the speed.
_power, _idle = synergy.power, synergy.idle
_power_of = functools.lru_cache(maxsize=400_000)(lambda team: _power(sorted(team)))
_idle_of = functools.lru_cache(maxsize=400_000)(lambda team: tuple(_idle(sorted(team))))


def remember(on=True):
    synergy.power = (lambda team: _power_of(frozenset(team))) if on else _power
    synergy.idle = (lambda team: _idle_of(frozenset(team))) if on else _idle


# ---- MEASURED ----------------------------------------------------------------
# captures/164026_0143.jpg shows the whole table: chance of a card of cost 1..5 at each store level
ODDS = {1: (100, 0, 0, 0, 0), 2: (100, 0, 0, 0, 0), 3: (100, 0, 0, 0, 0), 4: (65, 25, 10, 0, 0),
        5: (45, 33, 20, 2, 0), 6: (30, 40, 25, 5, 0), 7: (19, 30, 40, 10, 1), 8: (18, 25, 32, 22, 3),
        9: (15, 20, 25, 30, 10), 10: (5, 10, 20, 40, 25)}
EXP_NEEDED = {3: 4, 4: 6, 5: 16, 6: 36, 7: 48, 8: 60, 9: 72}  # level 10 is the maximum
ROUNDS = [(1, 1), (1, 2), (1, 4), (1, 5), (1, 6), (2, 1), (2, 3), (2, 4), (2, 5), (3, 1), (3, 3), (3, 4), (3, 5)]
SUPPLY_BEFORE = {(1, 4), (2, 3), (3, 3)}  # rounds 1-3, 2-2 and 3-2 are supply stages without shop or battle
REWARD, BOSS = {(1, 1), (1, 5), (2, 4), (3, 4)}, {(1, 6), (2, 5), (3, 5)}
START_LEVEL, START_COINS = 3, 3
EXP_COST, EXP_GAIN, REFRESH_COST = 4, 4, 2
INTEREST = 0  # twelve rounds were left with 20-32 coins saved and none of them paid interest


def base_coins(node):
    return 5 if node == (1, 1) else 15 if node in BOSS else 10


def streak_coins(streak):
    return 1 if streak < 2 else 2 if streak < 5 else 3


def bonus_coins(node):
    """Coins dropped by the enemies of a reward stage; the first one has none."""
    return 5 if node in REWARD and node != (1, 1) else 0


def exp_after(node):
    return {1: 10, 2: 12, 3: 12}[node[0]] if node in BOSS else {1: 6, 2: 8, 3: 12}[node[0]]


def sell_price(name, star):
    """Full price: seen for costs 1-4 at one star and cost 1 at two stars. Higher stars are a GUESS."""
    return UNITS[name][0] * 3 ** (star - 1)


# ---- SAMPLED -----------------------------------------------------------------
# reward orbs on the board at the start of a round: (coins, costs of the characters)
ORBS = {(1, 1): [(2, (2, 1, 1, 2)), (2, (1, 1, 1, 3)), (2, (1, 1, 1, 2))],
        (1, 2): [(6, ()), (9, (2,)), (9, ())],
        (1, 6): [(0, (2, 2, 2)), (0, (2, 2, 1, 1)), (0, (1, 1))],
        (2, 1): [(2, ())],
        (2, 5): [(0, (4, 4, 4)), (15, (3, 3, 4, 4)), (0, (4, 4))],
        (3, 1): [(2, ())],
        (3, 5): [(0, (4, 4)), (0, (4,))]}
SUPPLY = {(1, 4): [(2, 1, 3, 2, 2), (3, 3, 1, 2, 2), (4, 4, 4, 4, 4)],
          (2, 3): [(3, 3, 1, 3, 4), (4, 3, 4, 2, 3), (3, 4, 1, 4, 1)],
          (3, 3): [(5, 4, 3, 5, 4), (3, 5, 5, 4, 3), (5, 2, 5, 3, 2)]}
# investment strategies are chosen on entering these rounds; most of them only help in battle
STRATEGY = {(1, 2): [{}, {}, {"exp": 4, "cheap_exp": True}],
            (2, 1): [{}, {"coins": 3}, {}],
            (3, 1): [{}, {"coins": 15}, {"units": (4, 4, 4, 4, 5, 5)}]}
ENVIRONMENT = ["battle only", "Ahli Strategi", "Pengalaman Sukses"]

# reader.exp_missing on the full-size frames of levels 5-9: 12 of 19 right, once 20 too many at level 7 ("48" read as
# "68"), the rest unreadable. Levels 3 and 4 can never be read: it expects two digits after the slash.
READ_EXP, MISREAD_EXP_7 = 12 / 18, 1 / 6

# ---- GUESS -------------------------------------------------------------------
NOT_IN_SHOP = {"King Pom-Pom"}  # never among the 39 cards of cost 5 that were recorded (1% chance if it were sold)
POOL = {c: sorted(n for n in UNITS if UNITS[n][0] == c and n not in NOT_IN_SHOP) for c in range(1, 6)}
DRAG_FAILS = 0.1  # taken over from test_brain.py
STAR_POWER = 0.5  # extra strength per average star above the first
# No recorded battle was lost, so the strength that is really needed is unknown. It is taken as this share of the
# weakest recorded winner of the round (every winner counted with one star).
NEED = 0.7
LUCK = 0.15  # spread of the battle result
HP_LOSS = {1: 20, 2: 30, 3: 40}  # times the missing share of strength, at least a quarter of it

WINNERS = {
    "BOT2": {(1, 1): "Natasha|Evernight|Robin Summeretto",
             (1, 2): "Natasha|Pearl|Evernight|Robin Summeretto|Jing Yuan",
             (1, 4): "Natasha|Pearl|Evernight|Robin Summeretto|Jing Yuan|Aeon Aha",
             (1, 6): "Natasha|Pearl|Bailu|Evernight|Robin Summeretto|Jing Yuan|Aeon Aha",
             (2, 1): "Natasha|Pearl|Bailu|Evernight|Robin Summeretto|Jing Yuan|Mydei",
             (2, 3): "Natasha|Pearl|Bailu|Fu Xuan|Evernight|Robin Summeretto|Jing Yuan|Mydei",
             (2, 5): "Natasha|Robin Summeretto|Bailu|Fu Xuan|Tribbie|Evernight|Clara|Jing Yuan|Mydei",
             (3, 1): "Hanya|Aventurine|Bailu|Fu Xuan|Tribbie|Phainon|Clara|Jing Yuan|Mydei",
             (3, 3): "Hanya|Yunli|Bailu|Fu Xuan|Tribbie|Mydei|Phainon|Clara|Jing Yuan|Dan Heng Imbibitor Lunae",
             (3, 4): "Hanya|Yunli|Bailu|Fu Xuan|Tribbie|Mydei|Phainon|Clara|Jingliu|Dan Heng Imbibitor Lunae",
             (3, 5): "Hanya|Yunli|Bailu|Fu Xuan|Tribbie|Mydei|Blade|Clara|Jingliu|Dan Heng Imbibitor Lunae"},
    "BOT1": {(1, 1): "Fugue|Topaz & Numby|Lingsha",
             (1, 2): "March 7th|Evernight|Topaz & Numby|Lingsha|Robin",
             (1, 4): "March 7th|Cipher|Evernight|Sparkle|Lingsha|Robin",
             (2, 1): "March 7th|Cipher|The Dahlia|Evernight|Sparkle|Lingsha|Robin",
             (2, 3): "Black Swan|Cipher|The Dahlia|Hysilens|Evernight|Sparkle|Lingsha|Sunday",
             (2, 5): "Black Swan|Cipher|The Dahlia|Lingsha|Evernight|Sparkle|Mortenax Blade|Hysilens",
             (3, 1): "Black Swan|Cipher|The Dahlia|Lingsha|Kai|Evernight|Sparkle|Mortenax Blade|Hysilens",
             (3, 3): "Black Swan|Cipher|The Dahlia|Lingsha|Jade|Hysilens|Evernight|Sparkle|Mortenax Blade|Acheron",
             (3, 4): "Black Swan|Cipher|The Dahlia|Lingsha|Jade|Mortenax Blade|Evernight|Sparkle|The Herta|Acheron"}}


def _weakest_winner():
    found, last = {}, {}
    for node in ROUNDS:
        for match, teams in WINNERS.items():
            if node in teams:  # an unchanged team is listed once
                last[match] = synergy.power(sorted(teams[node].split("|")))
        found[node] = min(last.values())
    return found


WEAKEST = _weakest_winner()


class Game:
    """What the brain sees (the attributes of bot.View) and what its clicks do."""

    image = None
    bag, held, detail_reads = [], {}, 0

    def __init__(self, seed, need=NEED, environment=None):
        self.reading, self.readable = random.Random(seed + 0.5), {}
        self.rng, self.need = random.Random(seed), need
        self.i, self.lv, self.exp, self.c = 0, START_LEVEL, 0, START_COINS
        self.board, self.star = {}, {}
        self.hp, self.streak, self.losses = 100, 0, 0
        self.exp_cost, self.strategies, self.boosts = EXP_COST, 0, 3
        self.environment = self.rng.choice(ENVIRONMENT)
        self.environment = environment or self.environment
        self.orb_list, self.sel, self.offer = [], None, []
        self.counts, self.log = collections.Counter(), []
        self.screen = "board"
        self.enter()
        self.screen = "board"  # only the first round starts with the shop closed

    # ---- rounds ----
    node = property(lambda self: ROUNDS[self.i])

    def enter(self):
        """Start of a round: strategy, gifts, new shop."""
        node, rng = self.node, self.rng
        if self.environment == "Pengalaman Sukses" and self.lv >= 8 and self.boosts and self.i:
            self.boosts -= 1
            self.gain_exp(12)
        if node in STRATEGY or (node == (3, 5) and self.environment == "Ahli Strategi"):
            self.strategies += 1
            gift = rng.choice(STRATEGY[node]) if node in STRATEGY else {}
            self.c += gift.get("coins", 0) + (2 * self.strategies if self.environment == "Ahli Strategi" else 0)
            self.gain_exp(gift.get("exp", 0))
            self.cheap = getattr(self, "cheap", False) or gift.get("cheap_exp", False)
            self.orb_list += [rng.choice(POOL[c]) for c in gift.get("units", ())]
        coins, costs = rng.choice(ORBS.get(node, [(0, ())]))
        self.orb_list += ([coins] if coins else []) + [rng.choice(POOL[c]) for c in costs]
        self.roll()
        self.log.append({"node": node, "coins": self.c, "level": self.lv})
        self.screen = "shop"  # the game opens the shop by itself

    def roll(self):
        costs = self.rng.choices(range(1, 6), ODDS[self.lv], k=len(r.SHOP_X))
        self.shop = [self.rng.choice(POOL[c]) for c in costs]

    def gain_exp(self, amount):
        self.exp += amount
        while self.lv < 10 and self.exp >= EXP_NEEDED[self.lv]:
            self.exp -= EXP_NEEDED[self.lv]
            self.lv += 1

    def fielded(self):
        return [k for k in self.board if k[0] != "bench"]

    def strength(self):
        keys = self.fielded()
        if not keys:
            return 0.0
        stars = st.mean(self.star[k] for k in keys)
        return synergy.power(sorted({self.board[k] for k in keys})) * (1 + STAR_POWER * (stars - 1))

    def fight(self):
        node = self.node
        self.log[-1].update(left=self.c, level_left=self.lv, strength=self.strength())
        need = self.need * WEAKEST[node]
        ratio = 1.0 if not need else self.strength() * self.rng.lognormvariate(0, LUCK) / need
        self.log[-1]["won"] = ratio >= 1
        if ratio < 1:
            self.losses += 1
            self.streak = 0
            self.hp -= HP_LOSS[node[0]] * max(0.25, 1 - ratio)
        elif node not in REWARD:
            self.streak += 1
        self.screen = "result" if self.hp > 0 else "end_last"

    def after_result(self):
        node = self.node
        if self.i + 1 == len(ROUNDS):
            self.screen = "end_last"
            return
        self.c += base_coins(node) + streak_coins(self.streak) + bonus_coins(node) + INTEREST * (self.c // 10)
        self.gain_exp(exp_after(node))
        self.i += 1
        if self.node in SUPPLY_BEFORE:
            self.offer = [self.rng.choice(POOL[c]) for c in self.rng.choice(SUPPLY[self.node])]
            self.screen = "supply"
        else:
            self.enter()

    # ---- what the brain reads ----
    coins = property(lambda self: self.c)
    level = property(lambda self: self.lv)

    @property
    def exp_missing(self):
        """EXP missing as the reader sees it; one state always reads the same way."""
        if not 5 <= self.lv <= 9:
            return None
        if (self.lv, self.exp) not in self.readable:
            luck = self.reading.random()
            wrong = 20 if self.lv == 7 and luck > 1 - MISREAD_EXP_7 else 0
            self.readable[self.lv, self.exp] = (EXP_NEEDED[self.lv] - self.exp + wrong
                                                if luck < READ_EXP or wrong else None)
        return self.readable[self.lv, self.exp]

    room = property(lambda self: len(self.fielded()) < self.lv)
    cards = property(lambda self: [None if n is None else {"name": n, "x": x} for n, x in zip(self.shop, r.SHOP_X)])
    names = property(lambda self: dict(self.board))
    stars = property(lambda self: dict(self.star))  # taken as read without mistakes
    detail = property(lambda self: {"name": self.board[self.sel]})
    orbs = property(lambda self: [(0.67 + 0.02 * i, 0.2) for i in range(len(self.orb_list))])

    @property
    def lines(self):
        """Only the supply stage is read as text: the bonds under each of the five characters."""
        if self.screen != "supply":
            return []
        return [(r.clean(b), x, 0.45, b) for n, x in zip(self.offer, SUPPLY_X) for b in sorted(UNITS[n][1])]

    def positions(self):
        off = r.OFF_X[6 if self.lv < 8 else 7 if self.lv < 10 else 8]
        for row, xs in (("on", r.ON_X), ("off", off), ("bench", r.BENCH_X)):
            for i, x in enumerate(xs):
                yield row, i, x

    filled = property(lambda self: {(row, i): {"x": x, "y": r.ROW_Y[row]} for row, i, x in self.positions()
                                    if (row, i) in self.board})
    empty = property(lambda self: [(row, i, x, r.ROW_Y[row]) for row, i, x in self.positions()
                                   if (row, i) not in self.board])

    def learn(self, slot, name):
        pass

    def at(self, x, y):
        for row, i, px in self.positions():
            if abs(px - x) < 0.02 and abs(r.ROW_Y[row] - y) < 0.03:
                return row, i

    # ---- characters ----
    def add(self, name):
        """Put a one-star copy on the bench and merge three equal copies. False when there is no place."""
        same = [k for k in self.board if self.board[k] == name and self.star[k] == 1]
        slot = next((("bench", i) for i in range(9) if ("bench", i) not in self.board), None)
        if slot is None:
            if len(same) < 2:
                return False
            slot = ("bench", 9)  # the third copy merges at once
        self.board[slot], self.star[slot] = name, 1
        star = 1
        while star < 4:
            same = [k for k in self.board if self.board[k] == name and self.star[k] == star]
            if len(same) < 3:
                break
            keep = min(same, key=lambda k: (k[0] == "bench", k))  # the copy in the team stays there
            for k in same:
                if k != keep:
                    del self.board[k], self.star[k]
            star += 1
            self.star[keep] = star
            self.counts["merges"] += 1
        return True

    # ---- clicks ----
    def do(self, action):
        x, y = action["x"], action["y"]
        assert 0 <= x <= 1 and 0 <= y <= 1
        near = lambda p: abs(p[0] - x) < 0.004 and abs(p[1] - y) < 0.004
        if self.screen == "board":
            if action["action"] == "drag":
                self.drag(self.at(x, y), self.at(action["x2"], action["y2"]))
            elif near(SHOP):
                self.screen = "shop"
            elif near(FIGHT):
                self.fight()
            elif y == 0.2 and self.orb_list:  # orbs are clicked in order, so open the next one
                self.open_orb()
            elif self.at(x, y) in self.board:
                self.sel, self.screen = self.at(x, y), "detail"
        elif self.screen == "shop":
            self.buy(x, near)
        elif self.screen == "detail":
            if near(SELL):
                assert self.sel[0] == "bench", "sold somebody from the team"
                self.c += sell_price(self.board[self.sel], self.star[self.sel])
                self.counts["sold"] += 1
                del self.board[self.sel], self.star[self.sel]
            self.screen = "board"
        elif self.screen == "supply":
            if y > 0.8:
                if not self.add(self.offer[self.pick]):
                    self.orb_list.append(self.offer[self.pick])
                self.enter()
            else:
                self.pick = min(range(5), key=lambda i: abs(SUPPLY_X[i] - x))
        elif self.screen == "result":
            self.after_result()
        elif self.screen == "end_last":
            self.screen = "main"

    def open_orb(self):
        thing = self.orb_list[0]
        if isinstance(thing, int):
            self.c += thing
        elif not self.add(thing):
            self.orb_list.append(self.orb_list.pop(0))  # no place on the bench: the orb stays
            return
        self.orb_list.pop(0)

    def buy(self, x, near):
        if near(SHOP):
            self.screen = "board"
        elif near(EXP):
            cost = self.exp_cost - (getattr(self, "cheap", False) and self.lv >= 8)
            assert self.c >= cost and self.lv < 10, "EXP that cannot be bought"
            self.c -= cost
            self.counts["exp"] += 1
            self.gain_exp(EXP_GAIN)
        elif near(REFRESH):
            assert self.c >= REFRESH_COST, "refresh without coins"
            self.c -= REFRESH_COST
            self.counts["refreshes"] += 1
            self.roll()
        else:
            i = next(i for i, sx in enumerate(r.SHOP_X) if abs(sx - x) < 0.01)
            name = self.shop[i]
            assert name and self.c >= UNITS[name][0], "overspent"
            assert self.add(name), "bench full"
            self.c -= UNITS[name][0]
            self.counts["bought"] += 1
            self.shop[i] = None

    def drag(self, source, target):
        name = self.board.get(source)
        assert name, "dragged an empty place"
        if target is None or (target[0] != "bench" and target[0] not in rows(name)) or self.rng.random() < DRAG_FAILS:
            return
        other = self.board.get(target)
        if other and source[0] != "bench" and source[0] not in rows(other):
            return
        if other is None and source[0] == "bench" and target[0] != "bench" and not self.room:
            return
        star = self.star.pop(source)
        del self.board[source]
        if other:
            self.board[source], self.star[source] = other, self.star[target]
        self.board[target], self.star[target] = name, star


SUPPLY_X = (0.13, 0.315, 0.5, 0.684, 0.87)


@functools.lru_cache(maxsize=None)
def brain_module(path):
    """brain.py, or a changed copy of it given by its path, to try a proposal without touching the bot."""
    if path is None:
        return bot_brain
    spec = importlib.util.spec_from_file_location("brain_" + Path(path).stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(config, seed, need=NEED, environment=None, brain_path=None):
    """Play one match and describe how it ended."""
    module = brain_module(brain_path)
    game, brain, steps, waits = Game(seed, need, environment), module.Brain(config), 0, 0
    while True:
        steps += 1
        assert steps < 5000, "too many steps"
        try:
            actions = brain.decide(game)
        except module.Stop as reason:
            if str(reason) == "match finished":
                break
            if str(reason) != "nobody is on the field":
                raise
            game.hp = 0
            break
        waits = 0 if actions else waits + 1
        assert waits < 5, ("stuck", game.screen)
        for action in actions:
            game.do(action)
    team = {game.board[k] for k in game.fielded()}
    count = collections.Counter(b for n in team for b in UNITS[n][1])
    alive = game.hp > 0
    result = {"seed": seed, "alive": alive, "level": game.lv, "hp": game.hp, "losses": game.losses, "coins": game.c,
              "outside": sum(not UNITS[n][1] & set(MAIN) for n in team), "size": len(team),
              "stars": st.mean([game.star[k] for k in game.fielded()] or [0]), "strength": game.strength(),
              "core stars": st.mean(max((game.star[k] for k in game.fielded() if game.board[k] == n), default=0)
                                    for n in CORE),  # 0 for one who is not in the team
              "log": game.log, "team": sorted(team), "bonds": dict(count), **game.counts}
    for bond, goal in MAIN.items():
        result[bond] = count[bond]
        result["ok " + bond] = alive and count[bond] >= goal
    result["both"] = all(result["ok " + b] for b in MAIN)
    return result


# ---- comparison with the recordings --------------------------------------------
# coins left at the start of a battle, coins when the next shop opened, extra coins with a known reason
LEDGER = """HUMAN 1-1 2 8 0
HUMAN 1-4 13 25 0
HUMAN 1-5 22 39 0
HUMAN 1-6 9 26 0
HUMAN 2-3 7 21 0
HUMAN 2-4 1 21 0
HUMAN 2-5 0 18 0
HUMAN 3-1 0 13 0
HUMAN 3-3 17 27 0
HUMAN 3-4 16 31 0
BOT1 1-1 1 9 2 Ahli Strategi
BOT1 1-2 3 14 0
BOT1 1-4 5 17 0
BOT1 1-5 17 34 0
BOT1 1-6 32 53 4 Ahli Strategi
BOT1 2-1 20 32 0
BOT1 2-3 20 33 0
BOT1 2-4 22 42 2 Coin of Whimsy
BOT1 2-5 25 64 21 Ahli Strategi and Peppy Jalan-jalan+
BOT1 3-1 23 36 0
BOT1 3-3 3 16 0
BOT1 3-4 4 34 8 Ahli Strategi
BOT2 1-1 5 11 0
BOT2 1-2 3 14 0
BOT2 1-4 14 26 0
BOT2 1-5 2 19 0
BOT2 1-6 19 36 0
BOT2 2-1 21 33 0
BOT2 2-3 18 31 0
BOT2 2-4 22 40 0
BOT2 2-5 22 39 -1 module of Clara
BOT2 3-1 30 43 0
BOT2 3-3 11 24 0
BOT2 3-4 22 40 0"""

# (level, EXP) at the start of a battle and on its result screen
EXP_LEDGER = """HUMAN 1-1 3 0 4 2
HUMAN 1-5 6 4 6 10
HUMAN 1-6 7 2 7 12
HUMAN 2-3 8 0 8 8
HUMAN 2-4 8 28 8 36
HUMAN 2-5 9 0 9 12
HUMAN 3-1 9 44 9 56
BOT1 1-1 3 0 4 2
BOT1 1-2 5 8 5 14
BOT1 1-4 6 2 6 8
BOT1 1-6 6 12 6 22
BOT1 2-1 7 18 7 26
BOT1 2-3 8 2 8 10
BOT1 2-4 8 10 8 18
BOT1 2-5 8 18 8 30
BOT1 3-1 9 6 9 18
BOT2 1-1 3 0 4 2
BOT2 1-2 5 12 6 2
BOT2 1-4 6 2 6 8
BOT2 1-5 6 32 7 2
BOT2 1-6 7 2 7 12
BOT2 2-1 7 28 7 36
BOT2 2-3 8 0 8 8
BOT2 2-4 8 32 8 40
BOT2 2-5 9 0 9 12
BOT2 3-1 9 52 9 64"""

# (coins, level) when the shop of a round opened and when its battle started, for the two matches played by the bot
TIMELINE = {
    "BOT1": {(1, 1): (5, 3, 1, 3), (1, 2): (9, 4, 3, 5), (1, 4): (14, 5, 5, 6), (1, 5): (17, 6, 17, 6),
             (1, 6): (34, 6, 32, 6), (2, 1): (53, 6, 20, 7), (2, 3): (32, 7, 20, 8), (2, 4): (33, 8, 22, 8),
             (2, 5): (42, 8, 25, 8), (3, 1): (64, 8, 23, 9), (3, 3): (36, 9, 3, 10), (3, 4): (16, 10, 4, 10),
             (3, 5): (34, 10, 3, 10)},
    "BOT2": {(1, 1): (5, 3, 5, 3), (1, 2): (11, 5, 3, 5), (1, 4): (14, 6, 14, 6), (1, 5): (26, 6, 2, 6),
             (1, 6): (19, 7, 19, 7), (2, 1): (36, 7, 21, 7), (2, 3): (33, 7, 18, 8), (2, 4): (31, 8, 22, 8),
             (2, 5): (40, 8, 22, 9), (3, 1): (39, 9, None, None)},
    # restarted in round 3-1 with the brain that searches for missing members
    "BOT2 search": {(3, 1): (None, None, 30, 9), (3, 3): (41, 9, 11, 10), (3, 4): (24, 10, 22, 10),
                    (3, 5): (40, 10, 7, 10)}}
# cards of cost 1..5 in the 88 different shops that were recorded, by store level
SHOPS_SEEN = {3: (15, 0, 0, 0, 0), 4: (8, 2, 0, 0, 0), 5: (7, 2, 6, 0, 0), 6: (10, 11, 9, 5, 0), 7: (7, 3, 13, 5, 2),
              8: (10, 26, 32, 13, 4), 9: (14, 13, 10, 13, 5), 10: (2, 15, 40, 73, 53)}


def recorded_config(goals):
    """Settings of the older bot that played the recorded matches (old2/): it never searched before levelling."""
    return {"goals": goals, "level_goal": {"1": 7, "2": 9, "3": 10}, "save_tiers": [20], "level_up_rush": 12,
            "spend_all_from": [3, 3], "max_refresh": {"1": 0, "2": 4, "3": 12}, "max_copies": 9,
            "search_from_level": 99, "core": 0, "only_comp_from": [9, 9]}


def recorded_brain():
    """The brain from before the buying rules for stars, which is the one that played the recorded matches."""
    path = HERE / "old2" / "brain_before_stars.py"
    return str(path) if path.exists() else None


def ledger_errors():
    """[(match, round, predicted, seen, error)] for the income of every recorded round."""
    out, streak = [], {}
    for line in LEDGER.splitlines():
        match, node, left, seen, extra = line.split(" ", 5)[:5]
        node = tuple(map(int, node.split("-")))
        # the number of the streak printed on the result screen, which follows from the round
        streak = sum(n <= node and n not in REWARD for n in ROUNDS)
        predicted = int(left) + base_coins(node) + streak_coins(streak) + bonus_coins(node) + int(extra)
        out.append((match, node, predicted, int(seen), int(seen) - predicted))
    return out


def exp_errors():
    """Recorded battles after which the simulator gives another level or EXP."""
    out = []
    for line in EXP_LEDGER.splitlines():
        match, node, lv, exp, lv2, exp2 = line.split()
        game = Game(0)
        game.lv, game.exp = int(lv), int(exp)
        game.gain_exp(exp_after(tuple(map(int, node.split("-")))))
        if (game.lv, game.exp) != (int(lv2), int(exp2)):
            out.append((line, game.lv, game.exp))
    return out


def chi_square(seen, level):
    n = sum(seen)
    return sum((s - n * p / 100) ** 2 / (n * p / 100) for s, p in zip(seen, ODDS[level]) if p)


def odds_p_value(trials=4000, seed=1):
    """Chance of a table at least as unusual as the recorded one if ODDS is right."""
    rng, real = random.Random(seed), sum(chi_square(s, lv) for lv, s in SHOPS_SEEN.items())
    assert all(p or not s for lv, seen in SHOPS_SEEN.items() for s, p in zip(seen, ODDS[lv]))
    worse = 0
    for _ in range(trials):
        total = 0
        for lv, seen in SHOPS_SEEN.items():
            c = collections.Counter(rng.choices(range(5), ODDS[lv], k=sum(seen)))
            total += chi_square([c[i] for i in range(5)], lv)
        worse += total >= real
    return worse / trials


def step_aside():
    """Give way to the game and the live bot: worker processes run with low priority."""
    if sys.platform == "win32":
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass(ctypes.c_void_p(kernel.GetCurrentProcess()), 0x4000)  # below normal
    else:
        os.nice(5)


def _play(job):
    return play(*job)


def play_many(jobs, pool=None):
    """Results of play(*job) in the order of the jobs, from several processes."""
    if pool:
        return list(pool.map(_play, jobs, chunksize=max(1, min(25, len(jobs) // (4 * WORKERS)))))
    with concurrent.futures.ProcessPoolExecutor(WORKERS, initializer=step_aside) as pool:
        return play_many(jobs, pool)


def compare(matches=200):
    """Per recorded bot match: rows of (round, quantity, recorded, sim 5%, median, 95%)."""
    # BOT1 played another comp; both get the environment card of their match, the other gifts stay random
    own = recorded_config(dict(MAIN))
    settings = {"BOT1": (recorded_config({KEY["J"]: 5, KEY["A"]: 6}), "Ahli Strategi"), "BOT2": (own, "Pengalaman Sukses"),
                "BOT2 search": ({**own, "search_from_level": 8, "max_refresh": {"1": 0, "2": 10, "3": 20}},
                                "Pengalaman Sukses")}
    table = {}
    for match, (config, environment) in settings.items():
        jobs = [(config, 10_000 + s, NEED, environment, recorded_brain()) for s in range(matches)]
        logs = [{e["node"]: e for e in result["log"]} for result in play_many(jobs)]
        lines = []
        for node, values in TIMELINE[match].items():
            for key, seen in zip(("coins", "level", "left", "level_left"), values):
                sample = sorted(g[node][key] + (2 if node == (1, 1) and key == "coins" else 0)
                                for g in logs if node in g and key in g[node])
                if seen is not None and sample:
                    at = lambda q: sample[min(len(sample) - 1, int(q * len(sample)))]
                    lines.append((node, key, seen, at(0.05), at(0.5), at(0.95), st.mean(sample)))
        table[match] = lines
    return table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--matches", type=int, default=200)
    args = parser.parse_args()
    errors = ledger_errors()
    wrong = [e for e in errors if e[4]]
    print(f"income: {len(errors) - len(wrong)} of {len(errors)} recorded rounds predicted exactly")
    for e in wrong:
        print("  not explained", e)
    print(f"EXP: {len(EXP_LEDGER.splitlines()) - len(exp_errors())} of {len(EXP_LEDGER.splitlines())} battles exactly")
    print("shop costs by level against the odds table: p =", odds_p_value())
    for match, lines in compare(args.matches).items():
        print(match, "round quantity recorded | sim 5% median 95%")
        for node, key, seen, low, mid, high, mean in lines:
            print(f"  {node[0]}-{node[1]} {key:10} {seen:3} | {low:3} {mid:3} {high:3}  mean {mean:5.1f}"
                  + ("" if low <= seen <= high else "   OUTSIDE"))
        # the bot of stage 1 followed other saving rules than old2/, so only stages 2 and 3 test the simulator
        for key, first in itertools.product(("coins", "level", "left", "level_left"), (1, 2)):
            part = [l for l in lines if l[1] == key and l[0][0] >= first]
            if not part:
                continue
            print(f"  {key} from stage {first}: mean error {st.mean(l[6] - l[2] for l in part):+.2f}, "
                  f"mean absolute error {st.mean(abs(l[6] - l[2]) for l in part):.2f}, "
                  f"inside 5-95%: {sum(l[3] <= l[2] <= l[5] for l in part)}/{len(part)}")


remember()

if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # sets are walked in hash order, so fix it to repeat a run exactly
        import subprocess
        sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
