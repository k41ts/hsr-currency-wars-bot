"""Save screenshots of Honkai: Star Rail while it is the foreground window.

Read-only: no input is sent and the game process is not touched.
A frame is saved only when it differs enough from the last saved one.
Usage: python recorder.py [--once] [--minutes 60] [--max-frames 600]
"""
import argparse
import ctypes
import time
from ctypes import wintypes
from pathlib import Path

import mss
from PIL import Image, ImageChops, ImageStat

TITLE = "Honkai: Star Rail"
OUT = Path(__file__).parent / "captures"
INTERVAL = 2.0
MIN_DIFF = 6.0  # mean grayscale difference, 0-255

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND
ctypes.windll.shcore.SetProcessDpiAwareness(2)


def game_region():
    """Client area of the game in physical pixels, or None if not in front."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(wintypes.HWND(hwnd), title, 256)
    if title.value.strip() != TITLE:
        return None
    rect, origin = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(rect))
    user32.ClientToScreen(wintypes.HWND(hwnd), ctypes.byref(origin))
    if rect.right < 100 or rect.bottom < 100:
        return None
    return {"left": origin.x, "top": origin.y, "width": rect.right, "height": rect.bottom}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--minutes", type=float, default=60)
    parser.add_argument("--max-frames", type=int, default=600)
    args = parser.parse_args()

    OUT.mkdir(exist_ok=True)
    deadline = time.time() + args.minutes * 60
    previous, saved = None, 0
    with mss.MSS() as screen:
        while time.time() < deadline and saved < args.max_frames:
            region = game_region()
            if region:
                shot = screen.grab(region)
                image = Image.frombytes("RGB", shot.size, shot.rgb)
                thumb = image.convert("L").resize((160, 90))
                diff = 255.0 if previous is None else ImageStat.Stat(
                    ImageChops.difference(thumb, previous)).mean[0]
                if diff >= MIN_DIFF:
                    path = OUT / f"{time.strftime('%H%M%S')}_{saved:04d}.jpg"
                    image.save(path, quality=92)
                    previous, saved = thumb, saved + 1
                    print(path.name, image.size, f"diff={diff:.1f}", flush=True)
                    if args.once:
                        return
            time.sleep(INTERVAL)
    print(f"done, {saved} frames", flush=True)


if __name__ == "__main__":
    main()
