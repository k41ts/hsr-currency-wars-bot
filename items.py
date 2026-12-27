"""Equipment and Plot Armor icons, and the advice the game gives for every character (pictures in recs/)."""
from pathlib import Path
import reader  # adds libs/ to the path
import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
PARTS = ["pistol perdamaian", "bunga kehidupan", "bintang beruntung", "baterai foton", "pisau lipat",
         "bor aether", "zirah model produk massal", "sepatu roda"]
W, H = 2560, 1600


def icon(image, x, y, size, inner=0.78, side=32):
    """Normalised colour patch around a centre given as fractions of the screen."""
    half = size * inner / 2
    box = tuple(round(v) for v in (x * W - half, y * H - half, x * W + half, y * H + half))
    patch = np.asarray(image.crop(box).convert("RGB").resize((side, side), Image.BILINEAR), np.float32)
    patch = patch - patch.mean()
    return patch / (np.linalg.norm(patch) + 1e-6)


def match(a, b):
    """Correlation of two patches, tolerant to a shift of a few pixels."""
    core = b[3:-3, 3:-3]
    core = (core - core.mean()) / (core.std() + 1e-6)
    return float(cv2.matchTemplate(a.astype(np.float32), core.astype(np.float32), cv2.TM_CCOEFF_NORMED).max())


COLUMNS = (0.0, 0.0713, 0.1426)
ROWS = ((0.5966, 0.5807, 0.6125), (0.7544, 0.7387, 0.7704))  # item, first part, second part
BAG = [(0.961, 0.217 + 0.0638 * i) for i in range(7)]

_dir = HERE / "icons"
TEMPLATES = {p: icon(Image.open(_dir / f"{p}.png"), 0.5 * 118 / W, 0.5 * 118 / H, 110)
             for p in PARTS if (_dir / f"{p}.png").exists()}


# finished things that are not for everybody: the only character who can use it, or None for a mere ingredient
OWNER = {"kacamata hitam keren": "Silver Wolf LV.999", "berlian biru": None, "berlian merah": None}
SPECIAL = {n: icon(Image.open(_dir / f"{n}.png"), 0.5 * 118 / W, 0.5 * 118 / H, 92) for n in OWNER}


def special(patch, limit=0.75):
    """Name of an item from OWNER shown on a patch, or None."""
    score, name = max((match(patch, t), n) for n, t in SPECIAL.items())
    return name if score >= limit else None


def part(patch, limit=0.6):
    """Name of the basic part shown on a patch, or None."""
    scored = sorted(((match(patch, t), n) for n, t in TEMPLATES.items()), reverse=True)
    return scored[0][1] if scored and scored[0][0] >= limit and scored[0][0] - scored[1][0] > 0.06 else None


def advice(path):
    """(items, halos) advised on one picture: items are (picture, parts), the best ones first."""
    image = Image.open(path).convert("RGB")
    items = []
    for big, one, two in ROWS:
        for dx in COLUMNS:
            parts = tuple(sorted(part(icon(image, 0.5574 + dx, y, 44)) or "?" for y in (one, two)))
            items.append((icon(image, 0.5262 + dx, big, 96), parts))
    halos = []
    for i in range(4):
        x, y = 1347 + 137.5 * i, 729
        halo = image.crop((round(x - 36), round(y - 36), round(x + 36), round(y + 36)))
        r, g, b = np.asarray(halo, float).reshape(-1, 3).mean(0)
        if r > 1.4 * g:
            halos.append(np.asarray(halo.convert("L")))
    return items, halos


def advice_shown(lines):
    """True when the panel with the advised equipment is open next to the character card."""
    return any(phrase in t for t, *_ in lines for phrase in ("equipment rekomendasi", "equipment sekunder"))


def record(name, image, folder=HERE / "recs"):
    """Keep the advice shown on the screen for good. False when a recipe cannot be read."""
    path = folder / f"{name}.png"
    image.save(path)
    found = advice(path)
    if any("?" in parts for _, parts in found[0]):
        path.unlink()
        return False
    ADVICE[name] = found
    return True


ADVICE = {p.stem: advice(p) for p in sorted((HERE / "recs").glob("*.png"))}


TRACKING = 0.022  # the "Melacak Equipment" header of an applied strategy pushes the list down


def bag(image, tracking=False):
    """Items waiting in the column at the right: [(x, y, part name or None, patch)]."""
    found = []
    for x, y in BAG:
        y += TRACKING if tracking else 0
        px = np.asarray(image.crop((round(x * W) - 50, round(y * H) - 50, round(x * W) + 50, round(y * H) + 50)), float)
        sides = np.concatenate([px[20:80, 2:6].reshape(-1, 3), px[20:80, -6:-2].reshape(-1, 3)]).mean(0)
        if sides[1] < 60:
            break  # the dark red wall behind the list: no more items (red items have a light frame)
        found.append((x, y, part(icon(image, x, y, 92)), icon(image, x, y, 92)))
    return found


def fusion(image):
    """(x, y) of the confirm button while the game asks whether two parts in the list should be combined, or None."""
    rgb = np.asarray(image.convert("RGB"), int)
    def seen(x, y):
        cx, cy = round(x * W), round(y * H)
        return rgb[cy - 3:cy + 4, cx - 3:cx + 4].reshape(-1, 3).mean(0)
    for left in (0, 0.0175):  # with a second column in the list the question stands further left
        for y in np.arange(0.24, 0.75, 0.002):
            (r, g, b), (r2, g2, b2) = seen(0.949 - left, y), seen(0.888 - left, y)
            if (g > r + 35 and g > b + 15 and r2 > g2 + 45 and r2 > b2 + 45
                    and seen(0.93 - left, y).min() > 200 and seen(0.905 - left, y).min() > 200):
                return round(0.949 - left, 4), round(float(y), 3)
    return None


def halo_score(image, side, halos):
    """How well the Plot Armor on one side ("left"/"right") fits: (correlation, rank in the advice)."""
    cx = 0.2215 if side == "left" else 0.782
    area = np.asarray(image.crop((round(cx * W) - 130, 370, round(cx * W) + 130, 650)).convert("L"))
    best = (0.0, None)
    for rank, halo in enumerate(halos):
        for size in (112, 120, 128, 136, 144):
            big = cv2.resize(halo, (size, size), interpolation=cv2.INTER_CUBIC)
            best = max(best, (float(cv2.matchTemplate(area, big, cv2.TM_CCOEFF_NORMED).max()), rank),
                       key=lambda v: v[0])
    return best


UNDER = {"on": 0.0675, "off": 0.068, "bench": 0.068}  # items hang below the character
PITCH = 57.5 / W


def held(image, row, x, y):
    """Items of a character: list of part names, None for a finished item."""
    cy = y + UNDER[row]
    strip = np.asarray(image.crop((round(x * W) - 92, round(cy * H) - 14, round(x * W) + 92, round(cy * H) + 14)), float)
    ground = np.median(np.concatenate([strip[:, :5].reshape(-1, 3), strip[:, -5:].reshape(-1, 3)]), 0)
    busy = (strip.std(0).mean(1) > 14) | (np.abs(strip - ground).mean((0, 2)) > 25)
    count = min(3, round(busy.sum() / 54))
    found = []
    for i in range(count):
        cx = x + (i - (count - 1) / 2) * PITCH
        # a selected character stands a few pixels higher
        found.append(part(icon(image, cx, cy, 50), 0.55) or part(icon(image, cx, cy - 0.0045, 50), 0.55))
    return found
