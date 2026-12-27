"""What every character does and what every bond gives, to judge a team as a whole.

Roles, rows and bond steps come from the Honkai: Star Rail wiki (Currency Wars: Voyage Into the Canvas) and were
compared with the screens of the game. The weights that turn them into one number are estimates.
"""
import collections
import re

from units import KEY, UNITS, rows

# members needed for each step of a bond
STEPS = {KEY[k]: steps for k, steps in {
    "I": (3, 5, 7, 9), "T": (3, 5, 7, 10), "X": (2, 4, 6, 9), "M": (2, 4, 6, 8, 10), "U": (1, 2, 3, 4, 5, 6),
    "L": (2, 3, 4, 5), "H": (2, 3, 5, 7), "O": (2, 3, 4), "J": (2, 3, 4, 5), "P": (1, 2, 3, 4, 5, 6, 7, 8),
    "R": (2, 3, 4, 5, 6), "G": (1, 4), "c": (2, 4, 6, 8), "S": (3, 5, 7, 10), "d": (3, 5, 7, 9), "A": (2, 4, 6, 8),
    "B": (2, 4, 6, 8), "E": (3, 5, 6, 8), "C": (2, 4, 6), "p": (2, 4, 6, 8), "e": (2, 4, 6), "h": (2, 4, 6),
    "s": (2, 3), "m": (1,), "D": (1,), "K": (1,), "f": (1,), "g": (1,)}.items()}

# extra damage of the members at each step
MEMBERS = {KEY[k]: v for k, v in {
    "I": (.2, .4, 1, 3), "T": (.3, .6, 1.2, 3), "X": (.1, .3, .5, 1), "L": (.2, .4, .6, 2), "H": (.2, .3, .6, 1.2),
    "O": (.2, .4, .7), "c": (.2, .45, .8, 1.2), "S": (.2, .5, .8, 1.6), "d": (.2, .5, 1, 1.8),
    "A": (.15, .3, .6, 1.2), "B": (.3, .6, .9, 1.5), "E": (.15, .3, .5, .7), "p": (.2, .4, .8, 1.8),
    "e": (.25, .5, 1), "m": (.2,), "D": (.4,), "f": (.4,), "g": (.2,)}.items()}
# extra damage of the whole team at each step
SQUAD = {KEY[k]: v for k, v in {
    "A": (0, .25, .4, .5), "M": (.08, .15, .25, .4, .8), "U": (0, .02, .04, .06, .08, .1),
    "P": (.1, .2, .3, .45, .6, .8, 1, 1.3), "R": (.12, .24, .36, .48, .6), "G": (.15, .6), "C": (.1, .25, .5),
    "J": (.1, .1, .1, .1), "d": (.1, .15, .3, .8), "e": (.1, .1, .1), "h": (.02, .04, .6), "s": (.03, .06),
    "S": (.05, .1, .2, .5), "L": (.05, .1, .2, .4), "T": (.05, .1, .2, .5), "X": (.05, .1, .15, .3)}.items()}
PAIR = (0, .5, 1, 1.5)  # Jalinan Dunia Mimpi strengthens two chosen dancers

# share of the full damage a character deals, by the role shown on the card; the first word is the main one
_DEALS = """1.0 Acheron|The Herta|Aglaea|Ashveil|Serval|Blade|Himeko Nova|Aventurine Waveflair|Feixiao|Jingliu|Castorice|Rappa
1.0 Silver Wolf LV.999|Firefly|Hysilens|Evanescia|Jing Yuan|Boothill|Anaxa|Sparxie|Dan Heng Imbibitor Lunae
0.8 Clara|Kafka|Xueyi|Jade|Phainon|Mortenax Blade|Mydei|Yunli|Welt|Topaz & Numby|Black Swan|Evernight
0.4 Aventurine|Tribbie|Jiaoqiu|Guinaifen|Natasha|March 7th|Hyacine"""
DEALS = collections.defaultdict(lambda: 0.1)
for _line in _DEALS.split("\n"):
    _share, _names = _line.split(" ", 1)
    DEALS.update({n: float(_share) for n in _names.split("|")})

# support given to others: name -> (strength, bond whose members profit, or None for everybody)
_d, _b, _e, _c = KEY["d"], KEY["B"], KEY["E"], KEY["c"]
SUPPORT = {"Sparkle": (.3, None), "Robin": (.3, None), "Sunday": (.3, None), "Tribbie": (.25, None),
           "Cyrene": (.3, None), "Cipher": (.25, None), "Hanya": (.3, None), "Robin Summeretto": (.25, None),
           "Kai": (.25, None), "Cerydra": (.2, None), "Evernight": (.15, None), "Mortenax Blade": (.15, None),
           "Black Swan": (.12, None), "The Dahlia": (.15, None), "Jade": (.12, None), "Topaz & Numby": (.1, None),
           "Welt": (.08, None), "Lingsha": (.12, None), "Luocha": (.12, None), "Huohuo": (.2, None),
           "Fu Xuan": (.12, None), "March 7th": (.12, None), "Clara": (.1, None), "Phainon": (.1, None),
           "Yunli": (.1, None), "Mydei": (.05, None), "Pearl": (.1, None), "Guinaifen": (.1, None),
           "Jiaoqiu": (.4, _d), "Kafka": (.3, _d), "Fugue": (.4, _b), "Yao Guang": (.4, _e), "Aeon Aha": (.4, _e)}
EXTRA = {"The Dahlia": (.3, _b), "Black Swan": (.2, _d), "Guinaifen": (.2, _d), "Kai": (.2, _e), "Sparkle": (.2, _e)}
SUSTAIN = {"Lingsha", "Natasha", "Bailu", "Luocha", "Huohuo", "Hyacine", "Aventurine", "Fu Xuan", "Pearl",
           "Dan Heng Imbibitor Lunae"}
FOCUS = (3.0, 1.5)  # the best damage dealers also hold the equipment; everybody else counts once

assert set(DEALS) | set(SUPPORT) | set(EXTRA) | SUSTAIN <= set(UNITS)


def reached(bond, members):
    """Number of steps of a bond that are active."""
    if bond == KEY["G"]:  # works alone or as a full band only
        return 1 if members == 1 else 2 if members == 4 else 0
    return sum(members >= step for step in STEPS.get(bond, (2, 4)))


def is_support(name):
    return DEALS[name] < 0.5


def damage(name, row="on"):
    """Damage of a character alone."""
    return DEALS[name] * (0.75 + 0.25 * UNITS[name][0]) * (1.0 if row == "on" else 0.5)


def place(team, first=()):
    """Row of every member: those who must stand in one row, then the best damage dealers in front."""
    want = {n: rows(n)[0] for n in team if len(rows(n)) == 1}
    both = sorted((n for n in team if n not in want), key=lambda n: (-damage(n), n not in first, n))
    for name in both:
        want[name] = "on" if sum(r == "on" for r in want.values()) < 4 else "off"
    return want


def power(team):
    """Estimated strength of a set of characters, counting only effects that reach somebody."""
    where = place(team)
    count = collections.Counter(b for n in team for b in UNITS[n][1])
    level = {b: reached(b, c) for b, c in count.items()}
    squad = 1 + sum(SQUAD[b][k - 1] for b, k in level.items() if k and b in SQUAD)
    dream = level.get(KEY["J"], 0)
    dancers = sorted((n for n in team if KEY["J"] in UNITS[n][1]), key=lambda n: -damage(n, where[n]))[:2]
    dealt = []
    for name in team:
        own = 1 + sum(MEMBERS[b][level[b] - 1] for b in UNITS[name][1] if level[b] and b in MEMBERS)
        if dream and name in dancers:
            own += PAIR[dream - 1]
        for giver in team:
            for strength, only in filter(None, (SUPPORT.get(giver), EXTRA.get(giver))):
                if giver != name and (only is None or only in UNITS[name][1]):
                    own += strength
        dealt.append(damage(name, where[name]) * own)
    dealt.sort(reverse=True)
    total = sum(d * (FOCUS[i] if i < len(FOCUS) else 1) for i, d in enumerate(dealt))
    safe = 1.0 if SUSTAIN & set(team) else 0.85
    front = sum(r == "on" for r in where.values())
    return total * squad * safe * (1 - 0.15 * max(0, min(4, len(team)) - front))


def idle(team):
    """Members that share no active bond with the team and support nobody: wasted places."""
    count = collections.Counter(b for n in team for b in UNITS[n][1])
    return [n for n in team if not any(count[b] > 1 and reached(b, count[b]) for b in UNITS[n][1])
            and SUPPORT.get(n, (0, None))[0] < 0.2 and n not in SUSTAIN]
