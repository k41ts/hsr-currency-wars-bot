"""How good the investment strategies and environments are for this comp (0 bad, 10 great), by title."""
import difflib

STRATEGY = {
    "pekerjaan seumur hidup": 0, "rugi dulu untung kemudian": 0,  # nobody can be replaced any more; costs team HP
    "pertukaran tidak setara": 0,  # swaps team HP and coins: 100 HP became 19
    "respons super logistik": 7, "modal berlimpah": 8, "paket hadiah talenta": 8,
    "kekuatan panutan warna": 9, "diskusi lagi warna": 8, "diskusi lagi emas": 6, "paket orientasi": 7,
    "kekosongan orang berbakat": 7, "kelas menengah": 6, "hujan panah": 6, "integrasi huluhilir emas": 6,
    "berkat bintang beruntung": 6, "siapa cepat dia beruntung": 5, "investasi perak": 5, "mata taktis": 5,
    "pembaruan perlengkapan kapal": 5, "berlian merah berkilau": 5, "serigala penyendiri": 2, "tim trauma": 3,
    "mobilisasi rekan": 3, "lapor pendatang baru": 7, "berkat pistol perdamaian": 6, "keputusan yang efisien": 3, "interastral peace insurance": 1,
    "semakin terpuruk semakin berkobar": 1}
ENVIRONMENT = {"era pelangi": 9, "ahli strategi": 7, "dana berlebih": 6}


def rating(title, table):
    """Rating of the best matching title, or None for a card never seen before."""
    best = max((difflib.SequenceMatcher(None, title, known).ratio(), known) for known in table)
    return table[best[1]] if best[0] >= 0.8 else None
