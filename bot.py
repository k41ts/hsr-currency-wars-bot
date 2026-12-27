"""Plays one Currency Wars match locally: screenshots in, ordinary mouse clicks out.

Run start_driver.cmd first (it does the clicking), then this bot, and bring the game to the front.
From the Currency Wars menu it starts Overclock at the lowest difficulty. F12 stops it at once. It also stops when it
does not recognise the screen for a minute or when the same click keeps changing nothing.
Usage: python bot.py [--dry-run] [--minutes 90]
"""
import argparse
import ctypes
import json
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "libs"))

try:
    import mss
    import numpy as np
    from PIL import Image

    import reader

    import items
    from brain import Brain, Stop
    from driver import Stopped, game_rect, pause, user32, VK_F12
    from units import COMPANION, DAN_HENG, dan_heng, identify, learn
except Exception:
    (HERE / "bot.log").open("a", encoding="utf-8").write("import failed\n" + traceback.format_exc())
    raise

FACES = HERE / "faces.npz"
DRIVER_DIR = Path(os.environ.get("HSR_DRIVER_DIR", HERE))  # where the running driver.py was started
COMMANDS, DRIVER_LOG = DRIVER_DIR / "commands.jsonl", DRIVER_DIR / "driver.log"
LOG = HERE / "bot.log"
SHOTS = HERE / "shots"


class Faces:
    """Portraits the bot has already looked up, kept between runs."""

    def __init__(self, path=FACES):
        self.path, self.art, self.names = path, [], []
        if path and path.exists():
            data = np.load(path)
            self.art, self.names = list(data["art"]), [identify(str(n)[1:], []) or str(n) if str(n)[0] == "?" else str(n) for n in data["names"]]

    def find(self, art):
        if not self.art:
            return None
        score, i = max((reader.similar(art, a), i) for i, a in enumerate(self.art))
        return self.names[i] if score >= 0.82 else None

    def add(self, art, name):
        if self.find(art) != name:
            self.art.append(art)
            self.names.append(name)
            if self.path:
                np.savez_compressed(self.path, art=np.array(self.art), names=np.array(self.names))


class View:
    """Everything the brain may ask about one screenshot, read only when asked."""

    def __init__(self, image, faces):
        self.image, self.faces = image, faces
        self.lines = [] if reader.in_battle(image) else reader.lines_of(image)
        self.screen = reader.classify(image, self.lines)
        self._slots = None

    coins = property(lambda self: reader.coins(self.image))
    exp_missing = property(lambda self: reader.exp_missing(self.image))
    level = property(lambda self: reader.level(self.image))
    node = property(lambda self: reader.node(self.image, self.lines))
    room = property(lambda self: reader.has_room(self.image))
    cards = property(lambda self: reader.shop_cards(self.image))
    lock_open = property(lambda self: reader.lock_open(self.image))
    orbs = property(lambda self: reader.orbs(self.image))
    bag = property(lambda self: items.bag(self.image, any("melacak" in line[0] for line in self.lines)))
    fusion = property(lambda self: items.fusion(self.image))
    held = property(lambda self: {s: items.held(self.image, s[0], u["x"], u["y"]) for s, u in self.filled.items()
                                  if s[0] != "bench"})
    stars = property(lambda self: {s: reader.stars(self.image, u["x"], u["y"]) for s, u in self.filled.items()})
    waiting = property(lambda self: {s for s, u in self.filled.items() if s[0] == "bench" and reader.has_timer(self.image, u["x"])})
    has_item = property(lambda self: reader.item_waiting(self.image))

    @property
    def detail(self):
        card = reader.detail_card(self.image)
        if card:
            name = dan_heng(card["bonds"], card["allowed"]) or identify(card["name"], card["bonds"])
            if name is None:
                learn(card["name"], card["bonds"], card["allowed"], self.faces.path is not None)
                name = identify(card["name"], card["bonds"]) or "?" + card["name"]
            card["name"] = name
        return card

    def _read_slots(self):
        if self._slots is None:
            filled, empty = reader.slots(self.image)
            names = {s: self.faces.find(u["art"]) for s, u in filled.items()}
            names = {s: COMPANION if n == DAN_HENG and s[0] == "off" else n for s, n in names.items()}
            self._slots = filled, empty, names
        return self._slots

    filled = property(lambda self: self._read_slots()[0])
    empty = property(lambda self: self._read_slots()[1])
    names = property(lambda self: self._read_slots()[2])

    def learn(self, slot, name):
        art = self.arts.get(slot)
        if art is not None:
            self.faces.add(art, name)

    arts = {}


def say(text):
    line = time.strftime("%H:%M:%S ") + text
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def send(action, dry_run):
    """Pass one action to the elevated driver and wait for its answer."""
    if dry_run:
        return "DRY-RUN"
    start = DRIVER_LOG.stat().st_size
    with COMMANDS.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(action) + "\n")
    end = time.time() + 12
    while time.time() < end:
        for line in DRIVER_LOG.read_bytes()[start:].decode("utf-8", "replace").splitlines(keepends=True):
            if "EXIT" in line:
                raise Stop("the driver was stopped")
            if line.endswith("\n"):
                return line[9:].strip()
        time.sleep(0.03)
    raise Stop("the driver does not answer; run start_driver.cmd")


def keep(image, name):
    """Save a small copy of the screen, to review the match afterwards."""
    SHOTS.mkdir(exist_ok=True)
    image.resize((1280, 800)).save(SHOTS / f"{time.strftime('%H%M%S')}_{name}.jpg", quality=80)


def grab(screen):
    rect = game_rect()
    if rect is None:
        return None
    shot = screen.grab(dict(zip(("left", "top", "width", "height"), rect)))
    return reader.load(Image.frombytes("RGB", shot.size, shot.rgb))


def run(args):
    brain, faces = Brain(json.loads((HERE / "config.json").read_text(encoding="utf-8"))), Faces()
    end = time.time() + args.minutes * 60
    known_at, previous, repeats, arts, kept = time.time(), None, 0, {}, 0
    user32.GetAsyncKeyState(VK_F12)  # discard an earlier press
    with mss.MSS() as screen:
        while time.time() < end:
            pause(0.12)
            image = grab(screen)
            if image is None:  # game not in front: wait, send nothing
                known_at = time.time()
                continue
            view = View(image, faces)
            if view.screen == "unknown":
                if time.time() - kept > 6:
                    keep(image, "unknown")
                    kept = time.time()
                if time.time() - known_at > 60:
                    raise Stop("screen not recognised for a minute")
                continue
            known_at = time.time()
            if view.screen == "battle":
                previous, repeats = None, 0
                continue
            pause(0.15)  # the same screen must be seen twice, animations are not
            again = grab(screen)
            if again is None or View(again, faces).screen != view.screen:
                continue
            view = View(again, faces)
            view.arts = arts
            actions = brain.decide(view)
            if not actions:
                continue
            if view.screen == "board":
                arts = {s: u["art"] for s, u in view.filled.items()}
            repeats = repeats + 1 if (view.screen, actions) == previous else 0
            previous = (view.screen, actions)
            # buying experience is the only click that is normally repeated many times
            if repeats >= (25 if view.screen in ("shop", "difficulty") else 4):
                raise Stop(f"the same action changes nothing on {view.screen}")
            keep(again, view.screen)
            if view.screen == "board" and view.node is None and not (SHOTS / "round_unread.png").exists():
                again.save(SHOTS / "round_unread.png")  # full size, to see why the round could not be read
            say(f"{view.screen} {brain.node} {json.dumps(actions)}")
            for action in actions:
                result = send(action, args.dry_run)
                if not result.startswith(("OK", "DRY-RUN")):
                    say(result)
                    break
                pause(action["wait"])
        raise Stop("time limit")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="decide and log, but never click")
    parser.add_argument("--minutes", type=float, default=90)
    args = parser.parse_args()
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    say(f"START admin={bool(ctypes.windll.shell32.IsUserAnAdmin())} dry_run={args.dry_run}")
    try:
        run(args)
    except Stop as reason:
        say(f"STOP {reason}")
    except Stopped:
        say("STOP F12")
    except Exception:
        say("STOP crashed\n" + traceback.format_exc())
    if sys.stdin and sys.stdin.isatty():
        input("Press Enter to close.")


if __name__ == "__main__":
    main()
