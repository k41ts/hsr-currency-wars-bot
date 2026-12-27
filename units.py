"""Characters seen so far: name -> (cost, bonds). Bonds use short keys."""
import difflib
import json
import re
from pathlib import Path

KEY = {"M": "Merintis Jalur Perak", "A": "AoE ATK", "B": "Break", "P": "Pengembara Antarbintang",
       "G": "Band Perempuan", "T": "Taman Monster", "S": "Serangan Lanjutan", "X": "Armada Xianzhou",
       "J": "Jalinan Dunia Mimpi", "R": "Raksasa Kecil", "C": "Serangan Balasan", "K": "Pengelola Pasar Gelap",
       "D": "Twin Dragon's Call", "L": "Lima Petinggi Cloud", "U": "Serikat Dagang Astropolis",
       "I": "Permainan Bulan Imajinasi", "H": "Stellaron Hunter", "O": "Rumah Makan Chrysos",
       "h": "Pemulihan", "p": "Panggil", "s": "Perlindungan", "e": "Energy", "E": "Elation", "d": "DoT",
       "c": "Combo", "m": "Pengrajin Mesin", "g": "Galaxy Ranger", "f": "Pencuri Api"}

_RAW = """Acheron 4 AJ|The Dahlia 3 BJ|Evernight 1 pJT|Jade 5 KAU|Dan Heng Imbibitor Lunae 5 DLM|Himeko Nova 4 eM
Fu Xuan 3 sCR|Huohuo 4 heR|Tribbie 4 SR|Mortenax Blade 4 AHI|Blade 4 CL|Clara 5 mCP|Ashveil 5 gSI|Phainon 5 fO
Kafka 5 dH|Aglaea 5 cT|Xueyi 5 BX|Hyacine 4 hpT|Cyrene 4 pO|Serval 4 dG|Aventurine 4 sSP|Aventurine Waveflair 4 EU
Castorice 3 pO|Feixiao 3 SX|Jiaoqiu 3 dX|Jingliu 3 cL|Yao Guang 3 EU|Luocha 3 hP|Silver Wolf LV.999 3 EHI
The Herta 2 AP|Hysilens 2 dT|Bailu 2 hcL|Robin 2 SG|Firefly 2 BH|Guinaifen 1 dX|Jing Yuan 1 pL|Welt 1 AM|Lingsha 1 hAX
Kai 3 eHM|March 7th 1 MS|Sunday 2 cMI|Cipher 3 AT|Rappa 3 BG|Fugue 1 BP|Boothill 1 BP|Sparkle 2 EJR|Sparxie 1 EGI
Pearl 1 sUI|Mydei 2 COT|Yunli 2 CX|Robin Summeretto 2 epU|Topaz & Numby 1 US|Evanescia 2 eI|Anaxa 1 cT|Aeon Aha 4 E
Cerydra 1 cR|Black Swan 1 dJ|Natasha 2 hdP|Hanya 4 cX|King Pom-Pom 5 M"""

# rows read from the shop cards of a recorded match; everyone else may stand in both
_ON = """Acheron|Aeon Aha|Aglaea|Anaxa|Aventurine Waveflair|Boothill|Cyrene|Dan Heng Imbibitor Lunae|Feixiao|Firefly
Himeko Nova|Jiaoqiu|Kafka|Robin|Serval|Silver Wolf LV.999|Sparkle|The Herta|Xueyi""".replace("\n", "|").split("|")
_OFF = "King Pom-Pom|Cerydra|Black Swan|Natasha|Hanya|Ashveil|Bailu|Cipher|Fu Xuan|Huohuo|Jade|Pearl|Rappa|Yao Guang|March 7th".split("|")

UNITS = {}
for entry in _RAW.replace("\n", "|").split("|"):
    name, cost, keys = re.fullmatch(r"(.+) (\d) (\w+)", entry).groups()
    UNITS[name] = (int(cost), frozenset(KEY[k] for k in keys))

assert set(_ON + _OFF) <= set(UNITS)


_FILE = Path(__file__).parent / "learned.json"
_LEARNED = json.loads(_FILE.read_text(encoding="utf-8")) if _FILE.exists() else {}
for _name, (_cost, _bonds, _) in _LEARNED.items():
    UNITS.setdefault(_name, (_cost, frozenset(_bonds)))


def learn(name, bonds, allowed, save=True):
    """Remember a character missing from the table, as read from its detail card. Cost is a guess."""
    if len(name) < 3 or not bonds or name in UNITS:
        return
    UNITS[name] = (2, frozenset(bonds))
    _LEARNED[name] = [2, sorted(bonds), list(allowed)]
    if save:
        _FILE.write_text(json.dumps(_LEARNED, ensure_ascii=False, indent=1), encoding="utf-8")


def rows(name):
    """Rows this character may stand in."""
    if name in _LEARNED:
        return tuple(_LEARNED[name][2]) or ("on", "off")
    return ("on",) if name in _ON else ("off",) if name in _OFF else ("on", "off")


# Dan Heng Imbibitor Lunae in the front row brings this companion to the back row. It takes no place in the team
# and does not count for the bonds, so it is left out of UNITS on purpose.
DAN_HENG, COMPANION = "Dan Heng Imbibitor Lunae", "+Dan Heng Permansor Terrae"


def dan_heng(bonds, allowed):
    """His name is too small to read, but nobody else has these two bonds."""
    if {"Lima Petinggi Cloud", "Merintis Jalur Perak"} <= set(bonds):
        return COMPANION if tuple(allowed) == ("off",) else DAN_HENG
    return None


def identify(name, bonds, strict=False):
    """Canonical name for noisy OCR text, using the bonds as a second witness. None if unsure."""
    bonds, best = set(bonds), (0.0, None)
    plain = re.sub(r"[^a-z0-9]", "", name.lower())
    for known, (_, known_bonds) in UNITS.items():
        text = difflib.SequenceMatcher(None, plain, re.sub(r"[^a-z0-9]", "", known.lower())).ratio()
        same = len(bonds & known_bonds) / max(1, len(bonds | known_bonds))
        if text >= 0.9:
            return known
        best = max(best, (0.5 * text + 0.5 * same, known), key=lambda v: v[0])
    return best[1] if best[0] >= 0.72 and not strict else None
