"""Send commands to driver.py, wait for the results, then save a game screenshot.

Usage: python act.py OUT.jpg [--settle 1.5] ['{"action":"click","x":0.5,"y":0.5}' ...]
"""
import argparse
import sys
import time
from pathlib import Path

import mss
from PIL import Image

from recorder import game_region

HERE = Path(__file__).parent
COMMANDS, LOG = HERE / "commands.jsonl", HERE / "driver.log"

parser = argparse.ArgumentParser()
parser.add_argument("out")
parser.add_argument("commands", nargs="*")
parser.add_argument("--settle", type=float, default=1.5)
parser.add_argument("--width", type=int, default=1280)
parser.add_argument("--battle", type=float, default=0,
                    help="wait up to this many seconds for the battle to end")
parser.add_argument("--board", action="store_true", help="send nothing unless the board is usable")
args = parser.parse_args()


def in_battle(image):
    """True when the two white pause bars at the top right are visible."""
    w, h = image.size
    bars = [image.getpixel((round(x * w), round(0.04 * h))) for x in (0.9667, 0.9722)]
    gap = image.getpixel((round(0.9695 * w), round(0.04 * h)))
    return all(min(b) > 200 for b in bars) and min(gap) < 200


def result_shown(image):
    """True when the white continue button of the round result screen is visible."""
    w, h = image.size
    light = [image.getpixel((round(x * w), round(0.796 * h))) for x in (0.415, 0.425, 0.575, 0.585)]
    dark = [image.getpixel((round(x * w), round(0.796 * h))) for x in (0.385, 0.615)]
    return all(min(c) > 205 for c in light) and all(min(c) < 170 for c in dark)


def board_shown(image):
    """True when the board is usable: the shop button is white, so no shop or popup is open."""
    w, h = image.size
    spots = [image.getpixel((round(x * w), round(y * h))) for x, y in ((0.82, 0.915), (0.87, 0.915), (0.82, 0.83))]
    return all(min(c) > 140 for c in spots)


def grab():
    region = game_region()
    if region is None:
        sys.exit("game left the foreground")
    with mss.MSS() as screen:
        shot = screen.grab(region)
    return Image.frombytes("RGB", shot.size, shot.rgb)


deadline = time.time() + 15
while game_region() is None:
    if time.time() > deadline:
        sys.exit("game is not in front")
    time.sleep(0.3)

if args.board and not board_shown(grab()):
    grab().resize((1280, 800)).save(args.out, quality=88)
    sys.exit("board not usable, nothing sent, saved " + args.out)
if args.commands:
    start = LOG.stat().st_size
    with COMMANDS.open("a", encoding="utf-8", newline="\n") as f:
        f.write("".join(c + "\n" for c in args.commands))
    deadline = time.time() + 15 + 10 * len(args.commands)
    while True:
        lines = LOG.read_bytes()[start:].decode("utf-8", "replace").splitlines()
        if len(lines) >= len(args.commands) or any("EXIT" in x for x in lines):
            break
        if time.time() > deadline:
            sys.exit("driver did not answer: " + repr(lines))
        time.sleep(0.1)
    print("\n".join(lines))
time.sleep(args.settle)
if args.battle:
    start_limit = time.time() + 12
    while not in_battle(grab()):
        if time.time() > start_limit:
            grab().resize((1280, 800)).save(args.out, quality=88)
            sys.exit("battle never started, saved " + args.out)
        time.sleep(0.3)
    end, hits = time.time() + args.battle, 0
    while time.time() < end and hits < 2:
        hits = hits + 1 if result_shown(grab()) else 0
        time.sleep(0.4)
    print("battle ended" if hits >= 2 else "battle still running")
image = grab()
image.resize((args.width, round(args.width * image.height / image.width))).save(args.out, quality=88)
print("saved", args.out, image.size)
