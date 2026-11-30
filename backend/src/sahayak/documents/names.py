import re
import unicodedata
from difflib import SequenceMatcher

THRESHOLD = 0.85

HONORIFICS = frozenset(
    {"shri", "shree", "sri", "smt", "shrimati", "sh", "mr", "mrs", "ms", "ji", "late", "kumari"}
)

VOWELS = {
    "अ": "a",
    "आ": "a",
    "इ": "i",
    "ई": "i",
    "उ": "u",
    "ऊ": "u",
    "ऋ": "ri",
    "ए": "e",
    "ऐ": "ai",
    "ओ": "o",
    "औ": "au",
}
SIGNS = {
    "ा": "a",
    "ि": "i",
    "ी": "i",
    "ु": "u",
    "ू": "u",
    "ृ": "ri",
    "े": "e",
    "ै": "ai",
    "ो": "o",
    "ौ": "au",
    "ं": "n",
    "ँ": "n",
    "\u0903": "h",
}
CONSONANTS = {
    "क": "k",
    "ख": "kh",
    "ग": "g",
    "घ": "gh",
    "ङ": "n",
    "च": "ch",
    "छ": "chh",
    "ज": "j",
    "झ": "jh",
    "ञ": "n",
    "ट": "t",
    "ठ": "th",
    "ड": "d",
    "ढ": "dh",
    "ण": "n",
    "त": "t",
    "थ": "th",
    "द": "d",
    "ध": "dh",
    "न": "n",
    "प": "p",
    "फ": "ph",
    "ब": "b",
    "भ": "bh",
    "म": "m",
    "य": "y",
    "र": "r",
    "ल": "l",
    "व": "v",
    "श": "sh",
    "ष": "sh",
    "स": "s",
    "ह": "h",
    "ड़": "r",
    "ढ़": "rh",
    "क़": "k",
    "ख़": "kh",
    "ग़": "g",
    "ज़": "j",
    "फ़": "f",
}
VIRAMA = "्"
NUKTA = "़"


def transliterate(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    out: list[str] = []
    chars = list(text)
    i = 0
    while i < len(chars):
        ch = chars[i]
        if i + 1 < len(chars) and chars[i + 1] == NUKTA and ch + NUKTA in CONSONANTS:
            ch, i = ch + NUKTA, i + 1
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in CONSONANTS:
            out.append(CONSONANTS[ch])
            if nxt == VIRAMA:
                i += 1
            elif nxt not in SIGNS or nxt in ("ं", "ँ", "\u0903"):
                at_end = i + 1 >= len(chars) or not ("\u0900" <= nxt <= "\u097f")
                out.append("" if at_end else "a")
        elif ch in VOWELS:
            out.append(VOWELS[ch])
        elif ch in SIGNS:
            out.append(SIGNS[ch])
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _fold(text: str) -> str:
    text = transliterate(text).lower()
    text = re.sub(r"[^a-z\s]", " ", text)
    for old, new in (
        ("ksh", "x"),
        ("ks", "x"),
        ("jn", "gy"),
        ("w", "v"),
        ("z", "j"),
        ("ee", "i"),
        ("oo", "u"),
        ("ph", "f"),
        ("aa", "a"),
    ):
        text = text.replace(old, new)
    text = re.sub(r"(.)\1+", r"\1", text)
    return text


def tokens(name: str) -> list[str]:
    return [t for t in _fold(name).split() if t not in HONORIFICS]


def same_person(a: str, b: str) -> bool:
    left, right = tokens(a), tokens(b)
    if not left or not right:
        return False
    if set(left) <= set(right) or set(right) <= set(left):
        return True
    return SequenceMatcher(None, " ".join(left), " ".join(right)).ratio() >= THRESHOLD


def appears_in(name: str, text: str) -> bool:
    """Whether a name the model returned can be found in the words the person said."""
    spoken = _fold(text)
    glued = spoken.replace(" ", "")
    words = spoken.split()
    for token in tokens(name):
        if len(token) < 2:
            continue
        if token in glued:
            return True
        if any(SequenceMatcher(None, token, w).ratio() >= 0.75 for w in words):
            return True
    return False


DEVANAGARI = re.compile(r"^[\u0900-\u097f]+$")
NAME_FILLER = frozenset(
    {
        "मेरा",
        "मेरी",
        "नाम",
        "पूरा",
        "है",
        "हैं",
        "हूँ",
        "हूं",
        "मैं",
        "मै",
        "जी",
        "श्री",
        "श्रीमती",
        "स्मृति",
        "स्व",
    }
)


def _words(text: str) -> list[str]:
    cleaned = re.sub(r"[.,!?।]+", " ", unicodedata.normalize("NFC", text))
    return cleaned.split()


def heard_devanagari_name(text: str) -> str | None:
    """The name itself when the person answered in Devanagari only, without the filler words."""
    words = _words(text)
    if not words or not all(DEVANAGARI.match(w) for w in words):
        return None
    kept = [w for w in words if w not in NAME_FILLER]
    return " ".join(kept) if 1 <= len(kept) <= 4 else None


def appears_in_devanagari(name_hi: str, text: str) -> bool:
    spoken = set(_words(text))
    return any(w in spoken for w in _words(name_hi) if w not in NAME_FILLER)
