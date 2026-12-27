"""Click driver for Honkai: Star Rail. Run as administrator (the game is elevated).

Reads one JSON command per line from commands.jsonl and appends results to driver.log.
Only four actions exist: click, drag, scroll, esc. Coordinates are 0-1 fractions of
the game's client area. Nothing is sent unless the game is the foreground window.
Press F12 to stop. Exits by itself after --minutes.
"""
import argparse
import ctypes
import json
import time
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).parent
COMMANDS, LOG = HERE / "commands.jsonl", HERE / "driver.log"
TITLE, WINDOW_CLASS = "Honkai: Star Rail", "UnityWndClass"
VK_F12, VK_ESCAPE = 0x7B, 0x1B
LEFT_DOWN, LEFT_UP, WHEEL = 0x0002, 0x0004, 0x0800

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND


class Stopped(Exception):
    pass


def log(message):
    line = f"{time.strftime('%H:%M:%S')} {message}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def pause(seconds):
    end = time.time() + seconds
    while True:
        if user32.GetAsyncKeyState(VK_F12) & 0x8001:
            raise Stopped
        if time.time() >= end:
            return
        time.sleep(0.02)


def game_rect():
    """(left, top, width, height) of the game, or None when it is not in front."""
    hwnd = wintypes.HWND(user32.GetForegroundWindow())
    title, cls = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, title, 256)
    user32.GetClassNameW(hwnd, cls, 256)
    if title.value.strip() != TITLE or cls.value != WINDOW_CLASS:
        return None
    rect, origin = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    user32.ClientToScreen(hwnd, ctypes.byref(origin))
    return origin.x, origin.y, rect.right, rect.bottom


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise ValueError(f"expected a number in [{low}, {high}], got {value!r}")
    return value


def parse(line):
    raw = json.loads(line)
    if not isinstance(raw, dict):
        raise ValueError("command must be an object")
    action = raw.get("action")
    fields = {"click": ("x", "y"), "drag": ("x", "y", "x2", "y2"),
              "scroll": ("x", "y"), "esc": ()}
    if action not in fields:
        raise ValueError(f"unknown action {action!r}")
    command = {"action": action, "wait": number(raw.get("wait", 0.5), 0, 10)}
    for key in fields[action]:
        command[key] = number(raw.get(key), 0, 1)
    if action == "scroll":
        command["ticks"] = int(number(raw.get("ticks"), -20, 20))
    return command


def execute(command, dry_run):
    rect = game_rect()
    if rect is None:
        return "SKIPPED game not in front"
    if dry_run:
        return "DRY-RUN"
    left, top, width, height = rect

    def move(x, y):
        user32.SetCursorPos(left + round(x * (width - 1)), top + round(y * (height - 1)))

    action = command["action"]
    if action == "esc":
        user32.keybd_event(VK_ESCAPE, 0, 0, 0)
        time.sleep(0.05)
        user32.keybd_event(VK_ESCAPE, 0, 2, 0)
        return "OK"
    move(command["x"], command["y"])
    pause(0.08)
    if action == "scroll":
        step = 1 if command["ticks"] > 0 else -1
        for _ in range(abs(command["ticks"])):
            user32.mouse_event(WHEEL, 0, 0, ctypes.c_ulong(step * 120), 0)
            pause(0.05)
        return "OK"
    if game_rect() != rect:
        return "SKIPPED window changed"
    user32.mouse_event(LEFT_DOWN, 0, 0, 0, 0)
    try:
        pause(0.07)
        if action == "drag":
            for i in range(1, 21):
                t = i / 20
                move(command["x"] + (command["x2"] - command["x"]) * t,
                     command["y"] + (command["y2"] - command["y"]) * t)
                pause(0.02)
            pause(0.1)
    finally:
        user32.mouse_event(LEFT_UP, 0, 0, 0, 0)
    return "OK"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--minutes", type=float, default=150)
    args = parser.parse_args()
    ctypes.windll.shcore.SetProcessDpiAwareness(2)

    COMMANDS.write_text("", encoding="utf-8")  # never replay old commands
    offset, deadline = 0, time.time() + args.minutes * 60
    user32.GetAsyncKeyState(VK_F12)  # discard an earlier press
    log(f"READY admin={bool(ctypes.windll.shell32.IsUserAnAdmin())} dry_run={args.dry_run}")
    try:
        while time.time() < deadline:
            data = COMMANDS.read_bytes()[offset:]
            end = data.rfind(b"\n") + 1  # only complete lines
            offset += end
            for line in data[:end].splitlines():
                if not line.strip():
                    continue
                try:
                    command = parse(line)
                    result = execute(command, args.dry_run)
                except ValueError as error:
                    log(f"REJECTED {error}")
                    continue
                log(f"{result} {json.dumps(command)}")
                pause(command["wait"])
            pause(0.1)
        log("EXIT time limit")
    except Stopped:
        log("EXIT F12")


if __name__ == "__main__":
    main()
