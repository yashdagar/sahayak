"""Hindi number words read by code ("chausath" = 64, "dhai hazaar" = 2500).

The user's text is never rewritten: "do" (give), "ek" (a) and "saath" (with) are everyday words.
The values found are handed to the model as a hint next to what the user said.
"""

import re
import unicodedata

# 1 to 100: (romanised spellings, Devanagari spellings)
WORDS: dict[int, tuple[str, str]] = {
    1: ("ek", "एक"),
    2: ("do", "दो"),
    3: ("teen tin", "तीन"),
    4: ("char chaar", "चार"),
    5: ("paanch panch", "पाँच पांच"),
    6: ("chhe chhah che chah", "छह छः छे"),
    7: ("saat", "सात"),
    8: ("aath", "आठ"),
    9: ("nau", "नौ"),
    10: ("das dus", "दस"),
    11: ("gyarah gyara", "ग्यारह"),
    12: ("barah bara", "बारह"),
    13: ("terah tera", "तेरह"),
    14: ("chaudah chauda", "चौदह"),
    15: ("pandrah pandra", "पंद्रह पन्द्रह"),
    16: ("solah sola", "सोलह"),
    17: ("satrah satra", "सत्रह"),
    18: ("atharah athara", "अठारह"),
    19: ("unnees unnis", "उन्नीस"),
    20: ("bees bis", "बीस"),
    21: ("ikkees ikkis", "इक्कीस"),
    22: ("baees bais", "बाईस"),
    23: ("teyees teis", "तेईस"),
    24: ("chaubees chaubis", "चौबीस"),
    25: ("pachchees pachis pachees", "पच्चीस"),
    26: ("chhabbees chhabbis", "छब्बीस"),
    27: ("sattaees sattais", "सत्ताईस"),
    28: ("atthaees atthais", "अट्ठाईस"),
    29: ("untees untis", "उनतीस"),
    30: ("tees tis", "तीस"),
    31: ("iktees iktis", "इकतीस"),
    32: ("battees battis", "बत्तीस"),
    33: ("taintees taintis", "तैंतीस"),
    34: ("chauntees chauntis", "चौंतीस"),
    35: ("paintees paintis", "पैंतीस"),
    36: ("chhattees chhattis", "छत्तीस"),
    37: ("saintees saintis", "सैंतीस"),
    38: ("artees artis adtees", "अड़तीस"),
    39: ("untalees untalis", "उनतालीस"),
    40: ("chalees chalis chaalees", "चालीस"),
    41: ("iktalees iktalis", "इकतालीस"),
    42: ("bayalees bayalis", "बयालीस"),
    43: ("taintalees taintalis", "तैंतालीस"),
    44: ("chavalees chavalis chawalis", "चवालीस चौवालीस"),
    45: ("paintalees paintalis", "पैंतालीस"),
    46: ("chhiyalees chhiyalis", "छियालीस"),
    47: ("saintalees saintalis", "सैंतालीस"),
    48: ("artalees artalis adtalis", "अड़तालीस"),
    49: ("unchaas unchas", "उनचास"),
    50: ("pachaas pachas", "पचास"),
    51: ("ikyavan ikyawan", "इक्यावन"),
    52: ("bavan bawan baavan", "बावन"),
    53: ("tirpan", "तिरपन"),
    54: ("chauvan chauwan", "चौवन"),
    55: ("pachpan", "पचपन"),
    56: ("chhappan", "छप्पन"),
    57: ("sattavan sattawan", "सत्तावन"),
    58: ("atthavan atthawan", "अट्ठावन"),
    59: ("unsath unsaath", "उनसठ"),
    60: ("saath sath", "साठ"),
    61: ("iksath iksaath", "इकसठ"),
    62: ("baasath basath", "बासठ"),
    63: ("tirsath tirsaath", "तिरसठ"),
    64: ("chausath chausaath chaunsath chonsath", "चौंसठ चौसठ"),
    65: ("painsath painsaath", "पैंसठ"),
    66: ("chhiyasath chhiyasaath", "छियासठ"),
    67: ("sarsath sadsath", "सड़सठ"),
    68: ("arsath adsath", "अड़सठ"),
    69: ("unhattar", "उनहत्तर"),
    70: ("sattar", "सत्तर"),
    71: ("ikhattar", "इकहत्तर"),
    72: ("bahattar", "बहत्तर"),
    73: ("tihattar", "तिहत्तर"),
    74: ("chauhattar", "चौहत्तर"),
    75: ("pachhattar pachattar", "पचहत्तर"),
    76: ("chhihattar", "छिहत्तर"),
    77: ("satattar sathattar", "सतहत्तर"),
    78: ("athattar", "अठहत्तर"),
    79: ("unasi unaasi", "उनासी उन्यासी"),
    80: ("assi", "अस्सी"),
    81: ("ikyasi", "इक्यासी"),
    82: ("bayasi", "बयासी"),
    83: ("tirasi", "तिरासी"),
    84: ("chaurasi", "चौरासी"),
    85: ("pachasi", "पचासी"),
    86: ("chhiyasi", "छियासी"),
    87: ("sattasi satasi", "सतासी सत्तासी"),
    88: ("athasi atthasi", "अट्ठासी"),
    89: ("navasi nawasi", "नवासी"),
    90: ("nabbe nabbey", "नब्बे"),
    91: ("ikyanve", "इक्यानवे"),
    92: ("baanve banve", "बानवे"),
    93: ("tiranve", "तिरानवे"),
    94: ("chauranve", "चौरानवे"),
    95: ("pachanve", "पचानवे"),
    96: ("chhiyanve", "छियानवे"),
    97: ("sattanve", "सत्तानवे"),
    98: ("atthanve", "अट्ठानवे"),
    99: ("ninyanve", "निन्यानवे"),
}
MULTIPLIERS: dict[str, int] = {
    "sau": 100,
    "so": 100,
    "सौ": 100,
    "hazaar": 1000,
    "hazar": 1000,
    "hajar": 1000,
    "hajaar": 1000,
    "हज़ार": 1000,
    "हजार": 1000,
    "lakh": 100_000,
    "laakh": 100_000,
    "लाख": 100_000,
}
FRACTIONS: dict[str, float] = {"dhai": 2.5, "dhaai": 2.5, "ढाई": 2.5, "dedh": 1.5, "डेढ़": 1.5}
PLUS_HALF = frozenset({"saadhe", "sadhe", "साढ़े"})
PLUS_QUARTER = frozenset({"sava", "savaa", "sawa", "सवा"})
LESS_QUARTER = frozenset({"paune", "पौने"})
ADJUSTS = {
    **dict.fromkeys(PLUS_HALF, 0.5),
    **dict.fromkeys(PLUS_QUARTER, 0.25),
    **dict.fromkeys(LESS_QUARTER, -0.25),
}
# Everyday words that are also numbers: the hint says so.
AMBIGUOUS = frozenset({"saath", "sath", "das", "so"})
MAX_VALUE = 1_000_000_000
TOKEN = re.compile(r"[^\s.,!?।;:'\"()\[\]{}<>/-]+")


def _table() -> dict[str, float]:
    table: dict[str, float] = {}
    for value, (latin, devanagari) in WORDS.items():
        for word in (*latin.split(), *devanagari.split()):
            table[unicodedata.normalize("NFC", word)] = value
    return table | FRACTIONS


NUMBERS = _table()


def number_words(text: str | None) -> list[tuple[str, int]]:
    """Each run of number words with its value. A lone word below 11 is skipped: too ambiguous."""
    tokens = TOKEN.findall(unicodedata.normalize("NFC", (text or "").casefold()))
    found: list[tuple[str, int]] = []
    run: list[str] = []
    total = current = 0.0
    adjust = 0.0
    scaled = False

    def close() -> None:
        nonlocal total, current, adjust, scaled
        value = total + current
        words = list(run)
        wanted = scaled or value >= 11 or len(words) > 1
        if words and wanted and float(value).is_integer() and 0 < value < MAX_VALUE:
            found.append((" ".join(words), int(value)))
        run.clear()
        total = current = adjust = 0.0
        scaled = False

    for token in tokens:
        if token in ADJUSTS:
            if current:
                close()
            run.append(token)
            adjust = ADJUSTS[token]
        elif token in NUMBERS:
            if current and not scaled and run and run[-1] in NUMBERS:
                close()
            run.append(token)
            current += NUMBERS[token] + adjust
            adjust = 0.0
        elif token in MULTIPLIERS and (current or run):
            run.append(token)
            unit = MULTIPLIERS[token]
            current = (current or 1 + adjust) * unit
            adjust = 0.0
            scaled = True
            if unit >= 1000:
                total += current
                current = 0.0
        else:
            if run:
                close()
    if run:
        close()
    return found


def hint(text: str | None) -> str | None:
    found = number_words(text)
    if not found:
        return None
    shown = [
        f"{words} = {value}" + (" (if meant as a number)" if words in AMBIGUOUS else "")
        for words, value in found
    ]
    return "Number words heard: " + ", ".join(shown)
