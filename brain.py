"""Decides the next actions from what the reader saw. No screenshots, no clicks here."""
import collections
import functools
import itertools
import re
import cards
import items
import synergy
from units import UNITS, identify, rows

SELL, SHOP, FIGHT, EXP = (0.93, 0.813), (0.845, 0.86), (0.94, 0.716), (0.155, 0.85)
RANKS = ("besi hitam", "perunggu")  # ranks of the difficulty list from the bottom
LOCK = (0.851, 0.334)  # keeps the offers for the next round
REFRESH, CLOSE_DETAIL = (0.842, 0.44), (0.5, 0.71)
ADVICE_BUTTON, CLOSE_ADVICE = (0.776, 0.73), (0.27, 0.715)
GOOD_WORDS = {"koin": 3, "exp": 2, "surat perekrutan": 3, "kotak senjata": 2, "kekuatan": 2, "dmg": 2,
              "atk": 1, "refresh": 1, "equipment": 1, "prisma": 2, "dps": 1}
BAD_WORDS = {"tingkat musuh": -4, "kehilangan": -4, "berkurang": -2, "tidak dapat": -3,
             "mengorbankan": -4, "membayar": -2}


def click(x, y, wait=0.8):
    return {"action": "click", "x": round(x, 3), "y": round(y, 3), "wait": wait}


def drag(x, y, x2, y2, wait=0.7):
    return {"action": "drag", "x": round(x, 3), "y": round(y, 3), "x2": round(x2, 3), "y2": round(y2, 3), "wait": wait}


class Stop(Exception):
    """The bot must hand control back to the user."""


RANK = {}  # who gets equipment and Plot Armor first, filled in by rank_carries


# most damage first, last boss of 2026-12-27; Clara dealt none there although she held three items
MEASURED = ["Dan Heng Imbibitor Lunae", "Jingliu", "Blade"]


def rank_carries(goals):
    """Damage dealers of the comp come first, then other damage dealers, then supports."""
    best = lambda n: synergy.damage(n, rows(n)[0])
    dealers = sorted((n for n in UNITS if UNITS[n][1] & set(goals) and not synergy.is_support(n)),
                     key=lambda n: (-best(n), n))
    # damage measured in live matches beats the estimate
    dealers.sort(key=lambda n: MEASURED.index(n) if n in MEASURED else len(MEASURED))
    RANK.clear()
    RANK.update({n: i for i, n in enumerate(dealers)})
    for name in UNITS:
        RANK.setdefault(name, len(dealers) + (2 if synergy.is_support(name) else 0))


def carry_rank(name):
    return RANK.get(name, 12)


def locked(name):
    return "Twin Dragon's Call" in UNITS[name][1]


@functools.lru_cache(maxsize=4000)
def best_team(owned, size, fielded, off_slots, goals, strict=False):
    """The set of owned characters that activates the most. Members of the goal bonds always come first; others only
    fill places that no member can take, and never when strict. Bonds outside the goal count for nothing there."""
    goals = dict(goals)

    def single(name):
        return 4 * len(UNITS[name][1] & set(goals)) + synergy.damage(name) + 2 * synergy.SUPPORT.get(name, (0,))[0]

    fixed = [n for n in sorted(fielded) if locked(n)]
    pool = sorted((n for n in owned if n not in fixed), key=lambda n: (-single(n), n))[:12]
    members = [n for n in pool if UNITS[n][1] & set(goals)]
    if members and strict:
        pool = members
    take = max(0, min(size - len(fixed), len(pool)))
    best = (-1, -1e9, ())
    for take in range(take, 0, -1):  # a smaller team when the rows have no place for a full one
        for some in itertools.combinations(pool, take):
            inside = sum(n in members for n in some)
            if inside < best[0]:
                continue
            team = fixed + list(some)
            if sum(rows(n) == ("on",) for n in team) > 4 or sum(rows(n) == ("off",) for n in team) > off_slots:
                continue
            count = collections.Counter(b for n in team for b in UNITS[n][1])
            score = synergy.power(team) + 0.3 * len(fielded & set(team))
            for bond, goal in goals.items():  # members beyond the goal bring nothing more
                score += 3 * min(count[bond], goal) + 3 * synergy.reached(bond, min(count[bond], goal))
            score -= 4 * len(synergy.idle(team))
            best = max(best, (inside, score, tuple(team)))
        if best[2]:
            return best[2]
    return tuple(fixed)


class Brain:
    def __init__(self, config):
        self.config = config
        rank_carries(config["goals"])
        self.node = (1, 1)
        self.finished = False
        self.bought = {}
        self.team = set()         # different characters owned
        self.copies = collections.Counter()
        self.moved_on = False     # the round was counted up on its result screen
        self.step = None          # selected step of the difficulty list, 1 is the lowest
        self.board_seen = False   # after a restart the team is unknown until the board was read
        self.front, self.held, self.bag = {}, {}, []  # as last seen on the board
        self.front_tries = 0
        self.talked = set()       # lines clicked in the current talk
        self.replaced = set()     # cards exchanged on the current choice
        self.studied, self.studying = {}, None  # characters whose advice was looked up
        self.halo_names = set()   # characters that already got a Plot Armor
        self.reset()

    def reset(self):
        self.last_equip = None
        self.shopped = False
        self.sweeps = 0
        self.trail_tries = 0
        self.market_visits = 0
        self.choices = 0
        self.has_halo = set()     # front slots whose character already has a Halo
        self.halo_index = None
        self.halo_asks = 0
        self.failed = set()       # moves that changed nothing
        self.refilled = False     # the free places were tried a second time
        self.last_move = None
        self.rereads = 0          # times the board was read again after a drag
        self.asked = {}           # slot -> times inspected
        self.pending = None       # slot whose detail card was requested
        self.sell = None
        self.refreshes = 0
        self.equips = 0
        self.fusions = 0
        self.wish = None          # price of a missing member seen in the shop that was too dear
        self.lock_clicks = 0
        self.last_orbs = None
        self.unread = 0

    # ---- values ----
    def value(self, name):
        if name not in UNITS:
            return None
        cost, bonds = UNITS[name]
        return 3 * len(bonds & set(self.config["goals"])) + 0.5 * cost

    def wanted(self, name):
        return bool(UNITS[name][1] & set(self.config["goals"]))

    def text_score(self, text):
        score = sum(v for k, v in GOOD_WORDS.items() if k in text)
        score += sum(v for k, v in BAD_WORDS.items() if k in text)
        return score + sum(4 for g in self.config["goals"] if g.lower() in text)

    def best_card(self, view, xs, low, high):
        """Position of the text card with the best wording; the first one on a tie."""
        texts = {x: "" for x in xs}
        for text, x, y, _ in view.lines:
            if low < y < high:
                near = min(xs, key=lambda c: abs(c - x))
                if abs(near - x) < 0.13:
                    texts[near] += " " + text
        return max(xs, key=lambda x: self.text_score(texts[x]))

    def fit(self, text):
        """10 when a card strengthens a goal bond or its members, 0 when it is for another comp, else None."""
        import reader
        bonds = set()
        if any(word in text for word in ("ikatan", "emblem", "undangan")):  # "energy" alone is not the bond
            bonds = {b for _, all_bonds in UNITS.values() for b in all_bonds if reader.clean(b) in text}
        # the full name of a goal bond is enough when it is longer than one word
        bonds |= {b for b in self.config["goals"] if " " in reader.clean(b) and reader.clean(b) in text}
        # "hanya" is also the Indonesian word for "only": the character is meant after a number ("1 hanya")
        names = {n for n in UNITS if len(n) > 4 and re.search(rf"{r'[0-9] ' if n == 'Hanya' else ''}\b{re.escape(reader.clean(n))}\b", text)}
        if not bonds and not names:
            return None
        return 10 if bonds & set(self.config["goals"]) or any(self.wanted(n) for n in names) else 0

    def card_scores(self, view, xs, title, low, table):
        """Score of every card by the comp first, then by its title; unknown cards by their wording."""
        scores = {}
        for x in xs:
            mine = [(t, y) for t, cx, y, _ in view.lines if abs(cx - x) < 0.13]
            known = cards.rating(" ".join(t for t, y in mine if title[0] < y < title[1]), table)
            words = self.text_score(" ".join(t for t, y in mine if title[0] < y < low))
            scores[x] = known if known is not None else max(0, min(8, 4 + 0.5 * words))
            fit = self.fit(" ".join(t for t, y in mine if title[0] < y < low))
            scores[x] = fit if fit is not None else scores[x]
            whole = " ".join(t for t, y in mine if title[0] < y < low)
            if re.search(r"\b(menukar|mengorbankan|mengurangi|kehilangan|membayar)\b( \w+){0,2} hp\b", whole) and "musuh" not in whole:
                scores[x] = 0  # paid with the HP of the team
        return scores

    def best_unit_card(self, view, xs, low, high):
        import reader
        found = {x: set() for x in xs}
        for text, x, y, _ in view.lines:
            bond = reader.match_bond(text) if low < y < high else None
            near = min(xs, key=lambda c: abs(c - x))
            if bond and abs(near - x) < 0.07:  # the bond list on the left is not a card
                found[near].add(bond)
        gift = {x: 0.0 for x in xs}  # the part that comes with the character decides a tie
        for text, x, y, _ in view.lines:
            near = min(xs, key=lambda c: abs(c - x))
            if 0.60 < y < 0.66 and abs(near - x) < 0.09:
                gift[near] = max(gift[near], *(self.need(p) for p in items.PARTS if len(text) > 5 and p.startswith(text)), 0)
        return max(xs, key=lambda x: 10 * len(found[x] & set(self.config["goals"])) + gift[x])

    # ---- screens ----
    def decide(self, view):
        """List of actions; an empty list means wait."""
        if view.screen != "talk":
            self.talked = set()
        elif view.node and view.node > self.node:
            self.node = view.node
        handler = getattr(self, "on_" + view.screen, None)
        return handler(view) if handler else []

    def on_result(self, view):
        self.reset()  # a new round starts even if its number cannot be read
        if not self.moved_on:  # the shop opens before the board and does not show the round
            self.moved_on = True
            stage, number = self.node
            last = {1: 6, 2: 5, 3: 5}[stage]
            self.node = (stage, number + 1) if number < last else (stage + 1, 1) if stage < 3 else self.node
        return [click(0.5, 0.796, 1.5)]

    def on_final(self, view):
        return [click(0.5, 0.8, 1.5)]

    on_end_rating = on_end_page = on_final

    def on_end_last(self, view):
        self.finished = True
        return [click(0.5, 0.8, 1.5)]

    def on_main(self, view):
        if self.finished:
            raise Stop("match finished")
        return [click(0.83, 0.9, 2)]

    def on_submenu(self, view):
        return [click(0.969, 0.065, 2)]

    def on_modes(self, view):
        if any("masuki permainan overclock" in text for text, *_ in view.lines):
            return [click(0.853, 0.891, 2)]
        return [click(0.12, 0.385, 1.5)]

    def on_difficulty(self, view):
        """Go down to the lowest step (Besi Hitam 1), then up to step config["difficulty"] and start there.

        Every rank has three steps: 1-3 are Besi Hitam, 4-6 are Perunggu. Five wheel ticks move one step."""
        goal = self.config.get("difficulty", 1)
        if not 1 <= goal <= 3 * len(RANKS):
            raise Stop(f"difficulty {goal} is not supported")
        if any("memperoleh kunci pas" in text and 0.32 < y < 0.42 for text, x, y, _ in view.lines):
            self.step = 1
        elif self.step is None:
            return [{"action": "scroll", "x": 0.5, "y": 0.5, "ticks": -20, "wait": 0.6}]
        rank = RANKS[(self.step - 1) // 3]  # the arrow on the left can cover the first letters
        if not any(rank[-5:] in text and 0.24 < y < 0.4 for text, x, y, _ in view.lines):
            raise Stop(f"difficulty step {self.step} is not {rank}")
        if self.step < goal:
            self.step += 1
            return [{"action": "scroll", "x": 0.5, "y": 0.5, "ticks": 5, "wait": 1.5}]
        return [click(0.881, 0.895, 3)]

    def on_short_team(self, view):
        """The game asks whether to fight with free places; they are left free on purpose (only_comp_from)."""
        return [click(0.608, 0.61, 1.5)]

    def on_map(self, view):
        return [click(0.5, 0.94, 1.5)]

    def on_boss_intro(self, view):
        return [click(0.5, 0.71, 1.5)]

    def on_event(self, view):
        return [click(0.5, 0.8, 1.5)]

    def on_strategy(self, view):
        xs = (0.24, 0.5, 0.76)
        scores = self.card_scores(view, xs, (0.41, 0.48), 0.75, cards.STRATEGY)
        x = max(xs, key=scores.get)
        # every card can be replaced once for free: the best one is only given up when it is poor
        free = [c for c in xs if c not in self.replaced and (scores[c] < 6 if c == x else scores[c] < 10)
                and any("kesempatan refresh" in t and abs(cx - c) < 0.05 and not t.endswith(" 0") for t, cx, y, _ in view.lines if y > 0.74)]
        if free and scores[x] < 10:
            c = min(free, key=scores.get)
            self.replaced.add(c)
            return [click(c - 0.077, 0.764, 1.2)]
        self.replaced = set()
        return [click(x, 0.45), click(0.5, 0.91, 1.5)]

    def on_environment(self, view):
        xs = (0.23, 0.5, 0.77)
        scores = self.card_scores(view, xs, (0.36, 0.395), 0.7, cards.ENVIRONMENT)
        x = max(xs, key=scores.get)
        if scores[x] < 6 and "environment" not in self.replaced:  # one free exchange of all three
            self.replaced.add("environment")
            return [click(0.324, 0.91, 1.5)]
        return [click(x, 0.45, 1), click(0.59, 0.91, 1.5)]

    def on_supply(self, view):
        return [click(self.best_unit_card(view, (0.13, 0.315, 0.5, 0.684, 0.87), 0.4, 0.51), 0.42), click(0.881, 0.91, 1.5)]

    def opened(self):
        """A bench item was opened instead of a character; its place may hold another one next."""
        if self.pending is not None:
            self.asked.pop(self.pending, None)
            self.pending = None

    def on_letter(self, view):
        self.opened()
        return [click(self.best_unit_card(view, (0.324, 0.464, 0.603, 0.744), 0.22, 0.32), 0.22, 1.5)]

    def on_box(self, view):
        self.opened()
        ok = [(x, y) for text, x, y, _ in view.lines if text in ("ok", "0k") and 0.7 < x < 0.85 and 0.4 < y < 0.56]
        if not ok:
            return [click(self.best_item(view), 0.2, 1.5)]
        # a popup with an OK button: choose the character that serves the goals best
        named = [(self.value(name), x) for text, x, y, _ in view.lines if 0.27 < y < 0.34
                 and 0.22 < x < 0.88 for name in [identify(text, [], strict=True)] if name]
        return [click(max(named)[1] if named else 0.309, 0.22), click(*ok[0], 1.5)]

    def best_item(self, view):
        """Place of the most useful item in an opened weapon box."""
        titles = {x: " ".join(t for t, cx, y, _ in view.lines if abs(cx - x) < 0.07 and 0.27 < y < 0.325)
                  for x in (0.309, 0.46, 0.61, 0.762)}
        scores = {}
        for x, title in titles.items():
            parts = [p for p in items.PARTS if len(title) > 5 and (p.startswith(title) or title.startswith(p))]
            if parts:
                scores[x] = self.need(parts[0])
                continue
            patch = items.icon(view.image, x, 0.2, 110)
            scores[x] = max([10 - carry_rank(n) - i for n in self.front.values()
                             for i, (art, _) in enumerate(self.recipes(n)) if items.match(patch, art) > 0.6], default=0)
        return max(scores, key=lambda x: (scores[x], -x))

    def on_bond_pick(self, view):
        return [click(0.732, 0.22), click(0.777, 0.508, 1.5)]

    def on_hack(self, view):
        """Silver Wolf LV.999 asks which of her effects gets better: the glasses strengthen the team for the whole match."""
        x = next((x for t, x, y, _ in view.lines if "kacamata" in t and y < 0.45), 0.41)
        return [click(x, 0.27, 0.8), click(0.777, 0.51, 1.5)]

    def on_pair(self, view):
        done = click(0.777, 0.49, 1.5)
        if sum("sudah di" in text and y < 0.25 for text, x, y, _ in view.lines) >= 2:
            return [done]
        return [click(0.482, 0.22, 0.6), click(0.61, 0.22, 0.6), done]

    def on_tea(self, view):
        """Talk to the visitor (counts for a mission); the other card only heals."""
        for word in ("mengobrol", "goyang"):
            for text, x, y, _ in view.lines:
                if word in text and y > 0.7:
                    return [click(x, y, 1.5)]
        return []

    def on_talk(self, view):
        """Take the best offer of a visitor; "Kembali" at the bottom leaves without one."""
        for text, x, y, _ in view.lines:
            if text in ("ok", "0k") and x > 0.85 and y > 0.4:
                return [click(x, y, 1.5)]  # an offer is already selected
        back = min((y for text, x, y, _ in view.lines if text == "kembali" and 0.58 < x < 0.72), default=None)
        if back is None:
            return []
        # what the visitor says stands above the offers: of equal lines the lowest one, and none twice
        offers = [(self.text_score(text), y, x) for text, x, y, _ in view.lines
                  if x > 0.58 and 0.47 < y < back - 0.03 and text not in self.talked]
        if not offers:
            return [click(0.65, back, 1.5)]
        _, y, x = max(offers)
        self.talked |= {text for text, _, ty, _ in view.lines if ty == y}
        return [click(x, y, 1.5)]

    def on_choice(self, view):
        """Any popup of cards with an OK button: take the best text; try the others if nothing happens."""
        import reader
        cards = [(-self.text_score(text), y, x) for text, x, y, _ in view.lines
                 if 0.22 < x < 0.88 and 0.15 < y < 0.36 and not text.endswith("detail")]
        ok = reader.choice_ok(view.lines)
        if not cards:
            return []
        _, y, x = sorted(cards)[self.choices % len(cards)]
        self.choices += 1
        return [click(x, y, 0.8), click(*ok, 1.5)]

    def on_next(self, view):
        import reader
        return [click(*reader.next_button(view.lines), 1.5)]

    def on_proceed(self, view):
        return [click(0.5, 0.94, 1.5)]

    def on_odds(self, view):
        return [click(0.779, 0.273)]

    def on_intro(self, view):
        return [click(0.728, 0.91, 1.5)]

    def on_market(self, view):
        """Never touch the right card: it is paid with team HP. The left one costs coins."""
        self.market_visits += 1
        title = " ".join(t for t, x, y, _ in view.lines if 0.40 < x < 0.53 and 0.34 < y < 0.38)
        wanted = [p for p in items.PARTS if title.startswith(p) and self.need(p) >= 7]
        if wanted and self.market_visits == 1 and (view.coins or 0) >= 26:
            return [click(0.469, 0.25, 1.5)]
        return [click(0.5, 0.71, 1)]

    def on_trail_shop(self, view):
        # the first visit shows one free card that must be taken before the shop can be closed
        details = [x for text, x, y, _ in view.lines if text.endswith("detail") and 0.3 < y < 0.45]
        self.trail_tries += 1
        if details and self.trail_tries % 2 and any("astral express" in l[0] for l in view.lines):
            return [click(details[0], 0.24, 1.5)]
        return [click(0.5, 0.71)]

    def on_armor(self, view):
        """Choose the Plot Armor and its wearer together, following the advice of the game."""
        texts = {side: " ".join(t for t, x, y, _ in view.lines if abs(x - cx) < 0.11 and 0.38 < y < 0.67)
                 for side, cx in (("left", 0.22), ("right", 0.782))}
        options = []
        for index in range(4):
            name = self.front.get(index)
            if index in self.has_halo or name in self.halo_names or (self.front and name is None):
                continue
            for side, text in texts.items():
                fit, rank = items.halo_score(view.image, side, items.ADVICE.get(name, ([], []))[1])
                score = 12 - rank if fit >= 0.72 else 0.5 * self.text_score(text)
                # these take the wearer out of the team: away for some rounds, or turned into somebody else
                if "meninggalkan" in text or "berubah menjadi" in text:
                    score = -100
                if name and not self.wanted(name):  # a stand-in leaves the team again and takes the armor along
                    score -= 50
                bonus = -1.5 * carry_rank(name) if name else -abs(index - self.main_index)
                options.append((score + bonus, -index, side))
        _, index, side = max(options) if options else (0, -self.main_index, "left")
        self.halo_index = -index
        return [drag((0.419, 0.473, 0.527, 0.581)[-index], 0.565, 0.5, 0.42, 1.2),
                click(0.22 if side == "left" else 0.782, 0.4, 1), click(0.495, 0.87, 1.5)]

    def on_halo(self, view):
        """That character already has a Halo: give the new one to somebody else, or replace it at last."""
        # right after a restart the slot is unknown: then rule out the usual one
        self.has_halo.add(self.main_index if self.halo_index is None else self.halo_index)
        self.halo_asks += 1
        return [click(0.61 if self.halo_asks > 3 else 0.4, 0.61, 1.5)]

    main_index = 0
    level = None  # last level that could be read

    # ---- character card ----
    def on_detail(self, view):
        if items.advice_shown(view.lines):
            name, self.studying = self.studying, None
            if name:  # else the panel was still open when the bot started
                items.record(name, view.image)
            return [click(*CLOSE_ADVICE, 0.6)]
        slot, self.pending = self.pending, None
        card = view.detail
        if card is None:
            return [click(*CLOSE_DETAIL, 0.4)]
        if slot is not None:
            view.learn(slot, card["name"])
        if self.studying and card["name"] == self.studying and slot is not None:
            return [click(*ADVICE_BUTTON, 1)]
        self.studying = None
        if self.sell is not None:
            target, self.sell = self.sell, None
            # never sell anything but the character that was chosen
            if card["name"] == target:
                return [click(*SELL, 1.2)]
        return [click(*CLOSE_DETAIL, 0.4)]

    # ---- shop ----
    def reserve(self, coins, level, characters=True):
        """Coins that must stay unspent: the highest reached step of save_tiers; [0] saves nothing."""
        if self.node >= tuple(self.config["spend_all_from"]) or (characters and len(self.team) < level):
            return 0  # the end is near, or there are not enough characters to fill the team
        reached = [t for t in self.config["save_tiers"] if t <= coins]
        return max(reached) if reached else coins

    def missing(self):
        """Goal bonds that the characters owned cannot fill yet."""
        return [g for g, need in self.config["goals"].items() if sum(g in UNITS[n][1] for n in self.team) < need]

    def core(self):
        """The characters that carry the comp: the best damage dealers owned."""
        return sorted((n for n in self.team if self.wanted(n)), key=lambda n: (carry_rank(n), n))[:self.config["core"]]

    def cheapest_gap(self):
        """Cost of the cheapest character that would bring an unfinished goal bond closer, 0 without a gap."""
        gaps = set(self.missing())
        return min((UNITS[n][0] for n in UNITS if n not in self.team and UNITS[n][1] & gaps), default=0)

    def gap_price(self):
        """Coins to keep while refreshing: the dearest member an unfinished goal bond still needs, 0 without a gap."""
        price = 0
        for bond in self.missing():
            lacking = self.config["goals"][bond] - sum(bond in UNITS[n][1] for n in self.team)
            costs = sorted(UNITS[n][0] for n in UNITS if n not in self.team and bond in UNITS[n][1])
            price = max([price] + costs[:lacking][-1:])
        return price

    def copies_wanted(self, name):
        """Two stars for everybody in the comp, three stars for cheap core characters."""
        return 9 if name in self.core() and UNITS[name][0] <= 3 else 3

    def weak_core(self):
        return [n for n in self.core() if self.copies[n] < 3]

    def on_shop(self, view):
        if not self.board_seen:  # never spend before knowing the team and the round
            return [click(*SHOP, 1.2)]
        coins, level = view.coins, view.level
        if level is None and self.unread >= 2:
            level = self.level
        if coins is None or level is None:
            self.unread += 1
            if self.unread > 8:
                raise Stop("cannot read coins or level in the shop")
            return []
        self.unread, self.level = 0, level
        stage = str(self.node[0])
        budget = coins - self.reserve(coins, level)
        free = sum(1 for s in view.empty if s[0] == "bench")
        now = synergy.power(self.team)
        gain = {c["name"]: synergy.power(self.team | {c["name"]}) - now for c in view.cards if c and c["name"]}
        offers = sorted((c for c in view.cards if c and c["name"]),
                        key=lambda c: (c["name"] in self.team, c["name"] not in self.core(),
                                       self.copies[c["name"]] % 3 != 2, -self.value(c["name"]), -gain[c["name"]]))
        # while the comp has gaps, coins go to the missing members and not to more copies,
        # except for the second star of a main damage dealer
        gaps = level >= self.config["search_from_level"] and self.missing()
        for card in offers:
            name, cost = card["name"], UNITS[card["name"]][0]
            # the third copy makes a star at once, so it is always worth its price
            star = self.wanted(name) and self.copies[name] % 3 == 2
            if gaps and name in self.team and not star and not (name in self.core() and self.copies[name] < 3
                                                                and coins - cost >= self.cheapest_gap()):
                continue
            # outsiders only stand in while there are not enough characters for the team
            nobody_in_front = not any("on" in rows(n) for n in self.team)
            if nobody_in_front and "on" in rows(name) and cost <= coins and free > 0:  # no battle without a front
                self.team.add(name)
                self.copies[name] += 1
                return [click(card["x"], 0.15, 0.6)]
            stand_in = (not self.strict() and len(self.team) < level and cost <= 2 and name not in self.team)
            if ((self.wanted(name) and self.copies[name] < self.copies_wanted(name) or stand_in) and cost <= budget and free > 0
                    and self.bought.get(name, 0) < self.config["max_copies"]):
                self.bought[name] = self.bought.get(name, 0) + 1
                self.team.add(name)
                self.copies[name] += 1
                return [click(card["x"], 0.15, 0.6)]
        # a missing member is on offer but too dear: keep the coins, lock the shop and come back for it
        lock_open = getattr(view, "lock_open", None)
        dear = [UNITS[c["name"]][0] for c in offers if c["name"] not in self.team and UNITS[c["name"]][1] & set(self.missing())]
        self.wish = min(dear) if dear and lock_open is not None and free > 0 else None
        if lock_open is not None and lock_open == bool(self.wish) and self.lock_clicks < 3:
            self.lock_clicks += 1
            return [click(*LOCK, 0.8)]
        if self.wish:
            self.shopped = True
            return [click(*SHOP, 1.2)]
        # an unfinished comp needs its missing members more than another level
        search = level >= self.config["search_from_level"] + (self.cheapest_gap() >= 5) and (self.missing() or self.weak_core())
        if (search and self.refreshes < self.config["max_refresh"][stage] and free > 0
                and coins - self.reserve(coins, level, characters=False) >= max(4, 2 + self.gap_price())):
            self.refreshes += 1
            return [click(*REFRESH, 1)]
        # a level brings one more place, which is worth nothing while the places there are stay empty
        filling = self.node < tuple(self.config["fill_first_until"]) and len(self.team) < level
        if level < self.config["level_goal"][stage] and not filling:
            if coins - self.reserve(coins, level, characters=False) >= 4:  # a short team needs people, not EXP
                return [click(*EXP, 0.4)]
            if coins >= 4:
                missing = view.exp_missing  # nearly there: worth going below the savings
                if missing and (missing + 3) // 4 * 4 <= min(coins, self.config["level_up_rush"]):
                    return [click(*EXP, 0.4)]
        if self.front_tries and not any("on" in rows(n) for n in self.team) and coins >= 3 and self.refreshes < 5:
            self.refreshes += 1
            return [click(*REFRESH, 1)]
        if self.refreshes < self.config["max_refresh"][stage] and budget >= max(6, 2 + self.gap_price()) and free > 0:
            self.refreshes += 1
            return [click(*REFRESH, 1)]
        self.shopped = True
        return [click(*SHOP, 1.2)]

    # ---- board ----
    def on_board(self, view):
        if view.node and view.node > self.node:  # rounds only go forward; anything else is a misread
            self.reset()
            self.node = view.node
        if self.last_move and self.last_move[1][0] != "sell" and self.rereads < 6:
            # a drag never brings a new character: a new name is a portrait still covered by the bond glow
            if collections.Counter(view.names.values()) - collections.Counter(self.last_move[0].values()):
                self.rereads += 1
                return []
        self.rereads = 0
        asked = getattr(view, "fusion", None)
        if asked:  # the game shows what two parts become and waits for a yes
            self.fusions += 1
            if self.fusions > 24:
                raise Stop("the question about combining two parts does not go away")
            return [click(*asked, 1.0)]
        self.team = {n for n in self.usable(view).values() if n in UNITS}
        self.board_seen = True
        self.moved_on = False
        stars = getattr(view, "stars", {})
        self.copies = collections.Counter()  # three equal copies make the next star
        for slot, name in view.names.items():
            if name in UNITS:
                self.copies[name] += 3 ** ((stars.get(slot) or 1) - 1)
        if self.halo_index is not None:  # back on the board, so the Plot Armor was accepted
            self.halo_names.add(self.front.get(self.halo_index))
            self.halo_names.discard(None)
            self.halo_index = None
        if self.last_move:
            before, key = self.last_move
            if before == view.names:
                self.failed.add(key)
            self.last_move = None
        # with a full bench the game refuses to open orbs, so let spare() sell first
        bench_free = any(s[0] == "bench" for s in view.empty)
        orbs = view.orbs if self.sweeps < 8 and bench_free else []
        same, self.last_orbs = orbs and orbs == self.last_orbs, orbs
        if same:  # an orb is gone after one click: this is the picture on an open item card, so close the card
            self.sweeps += 3
            self.last_orbs = None
            return [click(*CLOSE_DETAIL, 0.4)]
        if orbs:
            self.sweeps += 1
            return [click(x, y, 0.15) for x, y in orbs[:12]]
        for slot, unit in view.filled.items():
            if view.names[slot] is None and self.asked.get(slot, 0) < 2:
                self.asked[slot] = self.asked.get(slot, 0) + 1
                self.pending = slot
                return [click(unit["x"], unit["y"], 0.5)]
        return self.arrange(view) or self.spare(view) or self.study(view) or self.equip(view) or self.leave(view)

    def usable(self, view):
        """Names by slot without the characters that cannot be fielded yet (an hourglass above them)."""
        waiting = getattr(view, "waiting", ())
        return {s: n for s, n in view.names.items() if s not in waiting}

    def strict(self):
        """From this round on a place stays empty rather than going to somebody outside the comp."""
        return self.node >= tuple(self.config["only_comp_from"])

    def plan(self, view, extra=0):
        """The best team that can be fielded with the characters owned: name -> row."""
        names = self.usable(view)
        field = {s: n for s, n in names.items() if s[0] != "bench"}
        size = len(field) + bool(view.room) - sum(n not in UNITS for n in field.values()) + extra
        fielded = {n: s[0] for s, n in field.items() if n in UNITS}
        owned = frozenset(n for n in names.values() if n in UNITS)
        off_slots = sum(1 for s in list(view.filled) + [e[:2] for e in view.empty] if s[0] == "off")
        team = best_team(owned, size, frozenset(fielded), off_slots, tuple(self.config["goals"].items()),
                         self.strict())
        if self.strict() and size > 0 and not any("on" in rows(n) for n in team):
            # a battle cannot start with nobody in front: one outsider stands in until a member can
            front = sorted((n for n in owned if "on" in rows(n)), key=lambda n: (-synergy.damage(n), n))
            if front:
                team = tuple(team)[:size - 1] + (front[0],)
        return synergy.place(team, {n for n, row in fielded.items() if row == "on"})

    def arrange(self, view):
        names, want = self.usable(view), self.plan(view)
        fielded = {n: s for s, n in names.items() if s[0] != "bench"}
        moves = []
        for name in sorted(want, key=lambda n: (-self.value(n), n)):
            row = want[name]
            here = fielded.get(name) or next((s for s, n in names.items() if n == name), None)
            if here is None or here[0] == row:
                continue
            if view.room or here[0] != "bench":
                moves += [(name, here, (r, i), x, y) for r, i, x, y in view.empty if r == row]
            # swap with someone who should not stand there
            moves += [(name, here, s, view.filled[s]["x"], view.filled[s]["y"]) for s, n in names.items()
                      if s[0] == row and n in UNITS and want.get(n) != row and not locked(n)
                      and (here[0] == "bench" or here[0] in rows(n))]
        # an outsider in the other row also makes room for a planned character still on the bench
        waiting = not view.room and any(n not in fielded for n in want)
        if self.strict() or waiting:  # outsiders leave the field; spare() sells them from the bench
            moves += [(n, s, ("bench", i), x, y) for s, n in names.items() for r, i, x, y in view.empty
                      if s[0] != "bench" and n in UNITS and n not in want and r == "bench"][:4]
        for name, here, target, x, y in moves:
            key = (name, *target)
            if key not in self.failed:
                self.last_move = (dict(view.names), key)
                return [drag(view.filled[here]["x"], view.filled[here]["y"], x, y)]
        return []

    def spare(self, view):
        """Sell bench characters outside the plan; with a nearly full bench also the weakest one."""
        names = view.names
        keep = set(self.plan(view, extra=0 if self.wish else 1))
        bench = [(self.value(n), s, n) for s, n in names.items()
                 if s[0] == "bench" and n in UNITS and ("sell", s, n) not in self.failed]
        choice = [b for b in bench if b[2] not in keep and not self.wanted(b[2])]
        if not choice and self.node >= tuple(self.config["spend_all_from"]) and self.missing():
            # the last rounds: spare copies pay for more searching
            fielded = {n for s, n in names.items() if s[0] != "bench"}
            choice = [b for b in bench if b[2] in fielded and b[2] not in self.core()
                      and self.copies[b[2]] % 3 != 2]  # one copy short of a star: keep
        if not choice and sum(1 for s in view.empty if s[0] == "bench") < 2:
            # only spare copies may go: the last copy of a comp member is never sold
            choice = [b for b in bench if sum(n == b[2] for n in names.values()) > 1]
        front = [n for n in names.values() if n in UNITS and "on" in rows(n)]
        choice = [b for b in choice if front != [b[2]]]  # the only one who can stand in front stays
        if not choice:
            return []
        # copies that do not bring a character closer to its next star go first, then the weakest character
        spare_copy = lambda b: self.copies[b[2]] <= self.copies_wanted(b[2]) and self.wanted(b[2])
        _, slot, name = min(choice, key=lambda b: (spare_copy(b), b[2] in self.core(), b))
        self.sell, self.pending = name, slot
        self.last_move = (dict(names), ("sell", slot, name))
        return [click(view.filled[slot]["x"], view.filled[slot]["y"], 0.5)]

    def recipes(self, name):
        """Items the game advises for a character, the best first; empty when the advice was not read yet."""
        return items.ADVICE.get(name, ([], []))[0]

    def study(self, view):
        """Look up the game's advice for characters on the field before any item is given away. Kept for good."""
        if not view.bag:
            return []
        field = sorted((carry_rank(n), s, n) for s, n in view.names.items() if s[0] != "bench" and n in UNITS and self.wanted(n))
        for _, slot, name in field:
            if name not in items.ADVICE and self.studied.get(name, 0) < 2:
                self.studied[name] = self.studied.get(name, 0) + 1
                self.pending, self.studying = slot, name
                return [click(view.filled[slot]["x"], view.filled[slot]["y"], 0.8)]
        return []

    def equip(self, view):
        front = {s[1]: n for s, n in view.names.items() if s[0] == "on" and n in UNITS}
        if not front:
            return []
        self.front = front
        self.main_index = min(front, key=lambda i: (carry_rank(front[i]), i))
        self.held = held = dict(view.held)
        self.bag = bag = [b for b in view.bag]
        if self.last_equip and self.last_equip[1] == len(bag):
            self.failed.add(self.last_equip[0])
        self.last_equip = None
        if not bag or self.equips >= 16:
            return []
        # stand-ins leave the team again, so items are only for members of the comp
        units = sorted((carry_rank(n), s, n) for s, n in view.names.items() if s in held and n in UNITS and self.wanted(n))
        # parts are combined in the list first; a finished item then goes to whoever the game advises it for
        last, choices = self.node >= (3, 5), []
        late = self.node >= (3, 1)  # from here on waiting for the right partner costs more than it brings
        for x, y, piece, patch in bag:
            others = [b[2] for b in bag if b[1] != y]
            special = items.special(patch) if piece is None else None
            if special:  # made for one character only, or just an ingredient
                choices += [(200, s, x, y) for _, s, n in units if n == items.OWNER[special] and len(held[s]) < 3]
                continue
            for rank, slot, name in units:
                loose = [p for p in held[slot] if p]
                free = len(held[slot]) < 3
                worth = -rank
                if piece is None:  # a finished item
                    fits = [i for i, (art, _) in enumerate(self.recipes(name)) if items.match(patch, art) > 0.6]
                    if free and fits:
                        choices.append((60 + worth - 2 * fits[0], slot, x, y))
                    elif free and self.node >= (2, 1):  # an item in the bag does nothing: the best fighter with a free place
                        choices.append((5 + worth, slot, x, y))
                    continue
                wanted = [set(p) if p[0] != p[1] else {p[0]} for _, p in self.recipes(name)]
                double = [p[0] == p[1] for _, p in self.recipes(name)]
                def makes(a, b):
                    return next((i for i, w in enumerate(wanted) if w == {a, b} and double[i] == (a == b)), None)
                if loose:
                    step = makes(piece, loose[0])
                    if step is not None:
                        choices.append((100 + worth - step, slot, x, y))
                    elif self.node >= (3, 5):  # last fight: any finished item beats a loose part
                        choices.append((10 + worth, slot, x, y))
                elif free:
                    steps = [m for o in others if o for m in [makes(piece, o)] if m is not None]
                    if steps:
                        step = min(steps)
                        x2, y2 = next(b[:2] for b in bag if b[1] != y and b[2] and makes(piece, b[2]) == step)
                        choices.append((80 + worth - step, "fuse", x, y, x2, y2))
                    elif late and any(others):  # any finished item beats two parts nobody uses
                        x2, y2 = next(b[:2] for b in bag if b[1] != y and b[2])
                        choices.append((15 + worth, "fuse", x, y, x2, y2))
                    elif last:
                        choices.append((3 + worth, slot, x, y))
        for _, slot, x, y, *onto in sorted(choices, key=lambda c: -c[0]):
            key = ("equip", slot, round(y, 2), len(bag), *(round(v, 2) for v in onto))
            if key not in self.failed:
                self.equips += 1
                self.last_equip = (key, len(bag))
                if onto:
                    return [drag(x, y, *onto)]
                return [drag(x, y, view.filled[slot]["x"], view.filled[slot]["y"])]
        return []

    def need(self, piece):
        """How useful one more basic part is for the best damage dealers."""
        names = self.front or {}
        best = 0.0
        for index, name in names.items():
            rank, own = carry_rank(name), self.held.get(("on", index), [])
            loose = [p for p in own if p] + [b[2] for b in self.bag if b[2]]
            for step, (_, parts) in enumerate(self.recipes(name)):
                if piece in parts:
                    other = parts[1] if parts[0] == piece else parts[0]
                    best = max(best, (8 if other in loose else 4) - 0.5 * step - rank)
        return best

    def leave(self, view):
        if self.wish and (view.coins or 0) >= self.wish:  # sold enough for the member that was too dear
            self.wish, self.shopped = None, False
        if not self.shopped:
            return [click(*SHOP, 1.2)]
        if not any(s[0] == "on" for s in view.names):
            if self.front_tries >= 6:
                raise Stop("nobody is on the field")
            self.front_tries += 1  # a drag can fail once without being impossible: try again, then look in the shop
            self.failed.clear()
            move = self.arrange(view)
            if move:
                return move
            self.refreshes = 0
            return [click(*SHOP, 1.2)]
        self.front_tries = 0
        if not self.strict() and view.room and self.failed and not self.refilled:
            self.refilled = True  # a drag can fail once without being impossible: try the free places again
            self.failed.clear()
            return self.arrange(view) or [click(*FIGHT, 1.5)]
        return [click(*FIGHT, 1.5)]
