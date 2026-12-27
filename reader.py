"""Turn a game screenshot into data. Positions are fractions, so any 16:10 size works."""
import difflib
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "libs"))

import cv2
import numpy as np
from PIL import Image

import ocr
from units import identify

W, H = 2560, 1600
GLYPHS = HERE / "glyphs.npz"

# (screen, [(phrase, x range, y range), ...]). First match wins; every phrase must appear
# inside its area, so text from tooltips or the bond list cannot trigger the wrong screen.
ANY = (0, 1)
SCREENS = [
    ("result", [("lanjutkan tantangan", ANY, (0.7, 0.9))]),
    ("final", [("finalisasi", ANY, (0.7, 0.95))]),
    ("end_rating", [("rating pertandingan", ANY, ANY)]),
    ("end_last", [("kembali ke perang mata uang", ANY, (0.7, 1))]),
    ("end_page", [("selanjutnya", ANY, (0.7, 1))]),
    ("strategy", [("silakan pilih strategi investasi", (0.3, 0.7), (0.05, 0.15)), ("panduan strategi", ANY, (0, 0.12))]),
    ("environment", [("lingkungan investasi", (0.3, 0.7), (0, 0.2)), ("sisa kesempatan", ANY, (0.85, 1))]),
    ("detail", [("rekomendasi", (0.6, 1), (0.6, 0.85))]),
    ("detail", [("equipment rekomendasi", (0.45, 0.75), (0.45, 0.65))]),
    ("odds", [("peluang refresh toko", (0.2, 0.5), (0.2, 0.35))]),
    ("intro", [("boss pertandingan ini", ANY, (0.15, 0.3)), ("berikutnya", (0.6, 0.9), (0.85, 0.95))]),
    ("supply", [("tahap suplai", (0.4, 0.6), (0.1, 0.2)), ("dipilih", (0.8, 1), (0.8, 0.9))]),
    ("bond_pick", [("silakan pilih satu ikatan untuk bergabung", (0.3, 0.8), (0.05, 0.2))]),
    ("hack", [("pilih satu efek retas", (0.3, 0.8), (0.05, 0.2))]),
    ("armor", [("memperoleh plot armor", (0.3, 0.7), (0, 0.2))]),
    ("pair", [("jalinan dunia mimpi", (0.4, 0.7), (0, 0.1)), ("detail", (0.3, 0.8), (0.32, 0.37)), ("0k", (0.7, 0.85), (0.45, 0.53))]),
    ("pair", [("pilih 2 karakter untuk menari", (0.3, 0.8), (0.05, 0.2)), ("detail", (0.3, 0.8), (0.32, 0.37))]),
    ("letter", [("surat perekrutan", (0.3, 0.8), (0, 0.1)), ("silakan pilih 1", (0.3, 0.8), (0.05, 0.15))]),
    ("choice", [("silakan pilih penguatan", (0.7, 0.85), (0.4, 0.5))]),  # an upgrade of Clara, not a weapon box
    ("box", [("silakan pilih 1", (0.3, 0.8), (0.05, 0.15))]),
    ("trail_shop", [("toko trailblaze", (0.3, 0.8), (0, 0.15))]),
    ("market", [("item bergilir", (0.3, 0.7), (0.05, 0.25))]),
    ("boss_intro", [("musuh kuat datang", ANY, (0.3, 0.5)), ("tekan bagian yang kosong", ANY, (0.6, 0.8))]),
    ("map", [("permukaan", ANY, ANY), ("tekan bagian yang kosong", ANY, (0.8, 0.95))]),
    ("tea", [("istirahat minum teh di balik layar", (0.3, 0.7), (0.1, 0.22))]),
    ("short_team", [("karakter yang dapat dikerahkan", (0.3, 0.7), (0.4, 0.5)), ("batas maksimum", (0.3, 0.7), (0.45, 0.55)),
                    ("batal", (0.3, 0.5), (0.57, 0.65))]),
    ("halo", [("mau mengganti halo lama", (0.3, 0.7), (0.4, 0.55))]),
    ("talk", [("kembali", (0.58, 0.72), (0.4, 0.95)), ("kembali ke menu", (0.8, 1), (0, 0.1))]),
    ("event", [("peristiwa ronde ini", ANY, (0.4, 0.5))]),
    ("difficulty", [("mulai pertandingan", (0.75, 1), (0.85, 0.95)), ("permainan overclock", (0, 0.3), (0.78, 0.87))]),
    ("modes", [("permainan standar", (0, 0.3), (0.15, 0.25)), ("hadiah rank", (0, 0.4), (0.85, 0.93))]),
    ("submenu", [("lv ascension", (0, 0.2), (0.03, 0.08))]),
    ("submenu", [("koneksi ikatan", (0, 0.2), (0.03, 0.08))]),
    ("submenu", [("bank data", (0, 0.2), (0.03, 0.08))]),
    ("submenu", [("ekspektasi profit", (0, 0.2), (0.03, 0.08))]),
    ("main", [("koneksi ikatan", (0.7, 1), ANY), ("bank data", ANY, ANY)]),
    ("proceed", [("tekan bagian yang kosong", ANY, ANY)]),
    ("proceed", [("tekan area kosong untuk melanjutkan", ANY, ANY)]),
    ("shop", [("refresh", (0.79, 0.9), (0.38, 0.46))]),
    ("shop", [("sembunyikan", (0.79, 0.9), (0.87, 0.94)), ("bertempur", (0.88, 1), (0.68, 0.76))]),
]


def load(source):
    image = source if isinstance(source, Image.Image) else Image.open(source)
    image = image.convert("RGB")
    return image if image.size == (W, H) else image.resize((W, H), Image.LANCZOS)


def clean(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def contains(text, phrase, cutoff=0.84):
    """Fuzzy substring test that tolerates small recognition errors."""
    if phrase in text:
        return True
    if len(phrase) < 6:
        return False
    n = len(phrase)
    return any(difflib.SequenceMatcher(None, phrase, text[i:i + n]).ratio() >= cutoff
               for i in range(0, max(1, len(text) - n + 1)))


def pixel(image, x, y):
    return image.getpixel((round(x * W), round(y * H)))


def in_battle(image):
    bars = [pixel(image, x, 0.04) for x in (0.9667, 0.9722)]
    return all(min(b) > 200 for b in bars) and min(pixel(image, 0.9695, 0.04)) < 200


def shop_button_lit(image):
    spots = [pixel(image, x, y) for x, y in ((0.82, 0.915), (0.87, 0.915), (0.82, 0.83))]
    return all(min(c) > 140 for c in spots)


def lines_of(image):
    """[(clean text, centre x, centre y, raw text)] for the whole frame."""
    return [(clean(t), (x0 + x1) / 2, (y0 + y1) / 2, t) for t, x0, y0, x1, y1 in ocr.read(image)]


# plain "go on" buttons that spend nothing; matched as the whole text of a line
NEXT_WORDS = {"buka", "lanjutkan", "berikutnya", "selanjutnya", "lanjut", "ambil", "ambil hadiah"}


def choice_ok(lines):
    """Centre of the OK button under a popup of cards lying over the board, or None."""
    for text, x, y, _ in lines:
        if 0.70 < x < 0.85 and 0.40 < y < 0.56:
            if text in ("ok", "0k"):
                return x, y
            if text.startswith("silakan pilih"):  # shown above the OK button while it is still grey
                return x, y + 0.045
    return None


def next_button(lines):
    """Centre of a single "go on" button at the bottom middle of the screen, or None."""
    found = [(x, y) for text, x, y, _ in lines if text in NEXT_WORDS and 0.38 < x < 0.62 and y > 0.78]
    return found[0] if len(found) == 1 else None


def classify(image, lines=None):
    """Name of the screen, or "unknown". Unknown must never be clicked."""
    if in_battle(image):
        return "battle"
    lines = lines_of(image) if lines is None else lines
    for name, rules in SCREENS:
        if all(any(contains(t, phrase) for t, x, y, _ in lines
                   if xs[0] <= x <= xs[1] and ys[0] <= y <= ys[1]) for phrase, xs, ys in rules):
            return name
    if any(contains(t, "tahap persiapan") and 0.4 < y < 0.55 for t, x, y, _ in lines):
        return "unknown"  # banner animation covers the board
    if shop_button_lit(image) and any(contains(t, "tahap persiapan") and y < 0.08 for t, x, y, _ in lines):
        return "board"
    if choice_ok(lines):
        return "choice"
    if next_button(lines):
        return "next"
    # the lone word on the button of a character card is sometimes missed in the full frame, never in a close-up
    if any(contains(clean(l[0]), "rekomendasi") for l in ocr.read(image, (0.72, 0.75, 0.99, 0.835))):
        return "detail"
    return "unknown"


# ---- numbers ---------------------------------------------------------------
def glyphs(image, box, min_height, max_height, after_coin=False, dark=False):
    """Digit-shaped blobs in a box, left to right, each scaled to 20x32."""
    x0, y0, x1, y1 = (round(v * s) for v, s in zip(box, (W, H, W, H)))
    rgb = np.asarray(image)[y0:y1, x0:x1].astype(int)
    if after_coin:
        gold = (rgb[..., 0] - rgb[..., 2] > 70).sum(axis=0) > 4
        if not gold.any():
            return []
        rgb = rgb[:, np.flatnonzero(gold).max() + 5:]
        if rgb.shape[1] < 12:
            return []
    gray = rgb.mean(axis=2)
    diff = np.abs(gray - np.median(gray))
    if diff.max() < 40:
        return []
    mask = (diff > 0.45 * np.percentile(diff, 99.5)).astype(np.uint8)
    if dark:  # black digits on a background of two shades
        mask = (gray < 0.5 * np.percentile(gray, 40)).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    found = []
    for x, y, w, h, area in stats[1:count]:
        if min_height <= h <= max_height and w <= h and x + w < mask.shape[1]:
            # keep the aspect ratio, otherwise "1" stretches into a block
            cell = np.zeros((32, 28), np.float32)
            width = min(28, max(2, round(w * 32 / h)))
            glyph = cv2.resize(mask[y:y + h, x:x + w] * 255, (width, 32), interpolation=cv2.INTER_AREA)
            left = (28 - width) // 2
            cell[:, left:left + width] = glyph
            found.append((x, cell / 255))
    return [g for _, g in sorted(found, key=lambda f: f[0])]


_templates = None


def digits(cells):
    """(number, worst score). number is None when any glyph is uncertain."""
    global _templates
    if _templates is None:
        data = np.load(GLYPHS)
        _templates = data["cells"], data["labels"]
    if not cells:
        return None, 0.0
    text, worst = "", 1.0
    for cell in cells:
        a = _templates[0].reshape(len(_templates[0]), -1)
        b = cell.ravel()
        score = (a @ b) / (np.linalg.norm(a, axis=1) * np.linalg.norm(b) + 1e-6)
        best = int(score.argmax())
        text, worst = text + str(_templates[1][best]), min(worst, float(score[best]))
    return (int(text) if worst >= 0.86 else None), worst


COIN_BOX = (0.815, 0.835, 0.8765, 0.88)
LEVEL_BOX = (0.13, 0.822, 0.188, 0.875)


def coins(image):
    return digits(glyphs(image, COIN_BOX, 26, 44, after_coin=True))[0]


def level(image):
    for dark in (False, True):
        value = digits(glyphs(image, LEVEL_BOX, 46, 66, dark=dark))[0]
        if value is not None and 1 <= value <= 10:
            return value
    return None


def parse_exp(text):
    """EXP still missing for the next level from "22/36"; the slash is often read as 1."""
    text = text.replace(" ", "")
    for digits in (1, 2):  # "2116" is 2/16, "10116" is 10/16
        found = re.fullmatch(r"(\d{%d})[/1](\d{1,2})" % digits, text)
        if found and int(found[1]) < int(found[2]) in (4, 6, 16, 36, 48, 60, 72):  # the totals of levels 3 to 9
            return int(found[2]) - int(found[1])
    return None


def exp_missing(image):
    """EXP missing for the next level, or None when two readings do not agree."""
    values = [parse_exp("".join(line[0] for line in ocr.read(image, (0.125, 0.865, 0.185, 0.895), scale)))
              for scale in (2, 3, 4)]
    values = [v for v in values if v is not None]
    return next((v for v in values if values.count(v) >= 2), None)


# ---- cards, slots and bonds --------------------------------------------------
BONDS = ["Merintis Jalur Perak", "AoE ATK", "Break", "Pengembara Antarbintang", "Band Perempuan",
         "Taman Monster", "Serangan Lanjutan", "Armada Xianzhou", "Jalinan Dunia Mimpi", "Raksasa Kecil",
         "Serangan Balasan", "Pengelola Pasar Gelap", "Twin Dragon's Call", "Lima Petinggi Cloud",
         "Serikat Dagang Astropolis", "Permainan Bulan Imajinasi", "Stellaron Hunter", "Rumah Makan Chrysos",
         "Pemulihan", "Panggil", "Perlindungan", "Energy", "Elation", "DoT", "Combo", "Pengrajin Mesin",
         "Galaxy Ranger", "Pencuri Api"]
SHOP_X = [0.255, 0.395, 0.535, 0.675, 0.815]
BENCH_X = [0.228, 0.293, 0.358, 0.423, 0.488, 0.553, 0.619, 0.684, 0.749]
ON_X = [0.387, 0.462, 0.538, 0.612]
OFF_X = {6: [0.315, 0.388, 0.462, 0.537, 0.611, 0.685],
         7: [0.275, 0.350, 0.425, 0.500, 0.573, 0.648, 0.722],
         8: [0.240, 0.315, 0.390, 0.462, 0.537, 0.610, 0.685, 0.757]}
ROW_Y = {"on": 0.385, "off": 0.602, "bench": 0.848}


def match_bond(text):
    text = clean(text)
    if len(text) < 3:
        return None
    scored = [(difflib.SequenceMatcher(None, clean(b), text).ratio(), b) for b in BONDS]
    best = max(scored)
    return best[1] if best[0] >= 0.72 else None


def markers(image, x, y, gap):
    """Rows a character may use, from its two small squares: filled top = on, filled bottom = off."""
    filled = [min(pixel(image, x, yy)) > 170 for yy in (y, y + gap)]
    return [row for row, ok in zip(("on", "off"), filled) if ok]


def shop_cards(image):
    """Five entries: None for an empty slot or {name, bonds, x}."""
    def read(picture, x, scale):
        rows = ocr.read(picture, (x - 0.062, 0.165, x + 0.062, 0.282), scale=scale)
        bonds = [b for b in (match_bond(t) for t, _, y0, _, _ in rows if y0 < 0.243) if b]
        name = " ".join(t for t, x0, y0, _, _ in rows if y0 >= 0.243 and x0 < x + 0.032)
        name = re.sub(r"[^A-Za-z0-9 .&'-]", " ", name)
        return re.sub(r"\s+", " ", re.sub(r"(\s+\d{1,2})+$", "", name)).strip(), bonds

    cards, bright = [], None
    for x in SHOP_X:
        name, bonds = read(image, x, 2)
        known = identify(name, bonds) if bonds and len(name) > 1 else None
        if bonds and not known:  # a card that is too dear is shown dark: read it again with more light
            bright = bright or image.convert("RGB").point(lambda v: min(255, int(v * 1.8)))
            for scale in (2, 3, 1):
                name2, bonds2 = read(bright, x, scale)
                known = identify(name2, bonds2 or bonds) if len(name2) > 1 else None
                if known:
                    name, bonds = name2, bonds2 or bonds
                    break
        if not bonds or len(name) < 2:
            cards.append(None)
            continue
        cards.append({"name": known, "text": name, "bonds": bonds, "x": x,
                      "rows": markers(image, x + 0.0485, 0.0788, 0.0147)})
    return cards


def detail_card(image):
    """Name, bonds and allowed rows of the selected character. The card always sits in one place."""
    box = (0.715, 0.215, 0.975, 0.40)
    rows = [(t, x0, (y0 + y1) / 2) for scale in (1, 2) for t, x0, y0, _, y1 in ocr.read(image, box, scale)]
    names = [t for t, x0, y in rows if y < 0.257 and 0.77 < x0 < 0.925 and len(clean(t)) > 1]
    if not names:
        return None
    place = " ".join(clean(t) for t, _, y in rows if 0.257 <= y < 0.29)
    allowed = [k for k in ("on", "off") if re.search({"on": r"(^|\W)on|don", "off": "off"}[k], place)]
    # the stats below move up when there are few bonds; their first line holds SPD or Charge
    stats = min([y for t, _, y in rows if y > 0.29 and clean(t) in ("spd", "charge", "spo")] + [0.38])
    text = " ".join(clean(t) for t, _, y in rows if 0.29 <= y < stats - 0.012)
    bonds = [b for b in BONDS if contains(text, clean(b))]
    return {"name": names[-1].strip(), "bonds": bonds, "allowed": allowed or ["on", "off"]}


def portrait(image, x, y):
    """Small colour thumbnail of a slot, or None when the slot is empty."""
    box = tuple(round(v) for v in ((x - 0.021) * W, (y - 0.040) * H, (x + 0.012) * W, (y + 0.030) * H))
    cell = np.asarray(image.crop(box).resize((20, 26), Image.BILINEAR)).astype(np.float32)
    # empty slots are flat; portraits have strong local contrast
    if cell.mean(axis=2).std() < 22:
        return None
    return cell


_star = None


def stars(image, x, y):
    """Number of stars below a portrait (1-4), or None when they cannot be read."""
    global _star
    if _star is None:
        _star = np.load(Path(__file__).parent / "star.npy")
    cx, cy = round(x * W), round(y * H)
    strip = np.asarray(image.crop((cx - 62, cy + 42, cx + 62, cy + 76)).convert("L"), np.float32)
    score = cv2.matchTemplate(strip, _star, cv2.TM_CCOEFF_NORMED).max(axis=0)
    middle = len(score) // 2
    near = lambda offset: float(score[middle + offset - 4:middle + offset + 5].max())
    # the stars are centred: one in the middle, two beside it, three again with one in the middle
    fit = {1: near(0), 2: min(near(-12), near(12)), 3: min(near(-23), near(0), near(23))}
    best = 3 if fit[3] > 0.6 and fit[3] > fit[2] else max((1, 2), key=fit.get)
    return best if fit[best] > 0.5 else None


def similar(a, b):
    """Correlation of two thumbnails, allowing a shift of one pixel."""
    best = -1.0
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            p = a[1 + dy:25 + dy, 1 + dx:19 + dx].ravel()
            q = b[1:25, 1:19].ravel()
            p, q = p - p.mean(), q - q.mean()
            best = max(best, float(p @ q / (np.linalg.norm(p) * np.linalg.norm(q) + 1e-6)))
    return best


def node(image, lines):
    """Stage such as "3-5" as (3, 5), or None."""
    def close(box, scale):
        return [(None, (a + c) / 2, (b + d) / 2, t) for t, a, b, c, d in ocr.read(image, box, scale=scale)]
    line, row, wide = (0.225, 0.058, 0.265, 0.09), (0.2, 0.035, 0.29, 0.09), (0.2, 0.055, 0.29, 0.092)
    for read in (lambda: lines, lambda: close(line, 1), lambda: close(row, 1), lambda: close(wide, 2), lambda: close(wide, 3)):
        for _, x, y, raw in read():
            found = re.fullmatch(r"\s*([1-3])\s*[-–—]\s*(\d)\s*", raw)
            if found and (0.2 < x < 0.3 or 0.44 < x < 0.5) and y < 0.1:  # preparation, or a visitor's header
                return int(found[1]), int(found[2])
    return None


def team_size(image):
    """(placed, limit) from the "9/9" counter above the field."""
    text = " ".join(l[0] for l in ocr.read(image, (0.45, 0.235, 0.56, 0.29), scale=2))
    found = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})", text)
    return (int(found[1]), int(found[2])) if found else None


def bonds_shown(lines):
    """Bond names in the list on the left."""
    return [b for b in (match_bond(t) for t, x, y, _ in lines if x < 0.17 and 0.19 < y < 0.74) if b]


def off_layout(image):
    """Number of off-field slots (6, 7 or 8), or None when it cannot be told apart."""
    pixels = np.asarray(image)[round(0.57 * H):round(0.63 * H)].astype(np.float32)
    best = []
    for count, xs in OFF_X.items():
        gaps = [(a + b) / 2 for a, b in zip(xs, xs[1:])] + [xs[0] - 0.038, xs[-1] + 0.038]
        worst = [pixels[:, round((g - 0.0015) * W):round((g + 0.0015) * W)].mean(axis=1).std(axis=0).mean()
                 for g in gaps]
        edges = 0
        for x in (xs[0], xs[-1]):  # the outermost slots must differ from the open field beside them
            inside = pixels[:, round((x - 0.02) * W):round((x + 0.02) * W)].mean(axis=(0, 1))
            side = x - 0.045 if x == xs[0] else x + 0.045
            outside = pixels[:, round((side - 0.004) * W):round((side + 0.004) * W)].mean(axis=(0, 1))
            edges += np.abs(inside - outside).sum() > 25
        best.append((edges, -float(np.mean(worst)), count))
    best.sort(reverse=True)
    return best[0][2] if best[0][0] == 2 else None


def has_room(image):
    """True when the team counter is cyan, which means another character fits."""
    box = np.asarray(image)[round(0.245 * H):round(0.282 * H), round(0.44 * W):round(0.56 * W)].astype(int)
    cyan = (box[..., 1] > 190) & (box[..., 2] > 190) & (box[..., 0] < 150)
    return int(cyan.sum()) > 300


def slots(image):
    """{(row, index): {x, y, art, rows}} for every occupied slot, plus the empty positions."""
    layout = off_layout(image)
    filled, empty = {}, []
    for row, xs in (("on", ON_X), ("off", OFF_X.get(layout, [])), ("bench", BENCH_X)):
        for i, x in enumerate(xs):
            art = portrait(image, x, ROW_Y[row])
            if art is None:
                empty.append((row, i, x, ROW_Y[row]))
            else:
                filled[row, i] = {"x": x, "y": ROW_Y[row], "art": art}
    return filled, empty


def lock_open(image):
    """True while the lock of the shop is open (blue), False when the offers are kept for the next round."""
    w, h = image.size
    area = np.asarray(image.convert("RGB").crop((int(0.8475 * w), int(0.337 * h), int(0.8555 * w), int(0.3435 * h))), int)
    return bool(((area[..., 2] > 170) & (area[..., 0] < 130)).mean() > 0.4)


def has_timer(image, x):
    """True when a label with an hourglass sits above the bench character at x: it cannot be fielded for some rounds."""
    w, h = image.size
    area = image.convert("RGB").crop((int((x - 0.022) * w), int(0.781 * h), int((x - 0.014) * w), int(0.792 * h)))
    return np.asarray(area)[..., 2].mean() < 45


def item_waiting(image):
    """True when an equipment item lies in the first place of the list on the right."""
    box = tuple(round(v) for v in (0.948 * W, 0.198 * H, 0.974 * W, 0.238 * H))
    return float(np.asarray(image.crop(box)).astype(np.float32).mean(axis=2).std()) > 30


def orbs(image):
    """Centres of the reward orbs lying in the area right of the on-field row."""
    x0, y0 = round(0.655 * W), round(0.165 * H)
    area = np.asarray(image)[y0:round(0.435 * H), x0:round(0.853 * W)].astype(int)
    mask = (area[..., 1] > 105).astype(np.uint8)  # the field itself is purple, with little green
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8))  # drops thin border lines
    count, _, stats, centres = cv2.connectedComponentsWithStats(mask)
    return [((cx + x0) / W, (cy + y0) / H) for (x, y, w, h, area_), (cx, cy) in zip(stats[1:], centres[1:])
            if 22 <= w <= 260 and 22 <= h <= 260 and area_ > 400]
