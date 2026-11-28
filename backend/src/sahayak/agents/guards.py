import re
from functools import cache

from sahayak.schemes.sync import load_schemes

MAX_SAY_WORDS = 25
MONEY_WORDS = ("₹", "rupaye", "rupaiye", "rupees", "rupee", "रुपये", "रुपए", "रुपया")
ELIGIBILITY_WORDS = (
    "milegi",
    "milega",
    "eligible",
    "paatra",
    "yogya",
    "मिलेगी",
    "मिलेगा",
    "पात्र",
    "योग्य",
)
SCHEME_NICKNAMES = (
    "budhapa pension",
    "budhape wali",
    "vriddha pension",
    "vridhavastha",
    "old age pension",
    "vidhwa pension",
    "widow pension",
    "ration card",
    "rashan card",
    "kotedar card",
    "aay praman",
    "income certificate",
    "बुढ़ापा पेंशन",
    "वृद्धावस्था",
    "विधवा पेंशन",
    "राशन कार्ड",
    "आय प्रमाण",
)
ENGLISH_WORDS = frozenset(
    [
        "the",
        "is",
        "are",
        "you",
        "your",
        "please",
        "what",
        "when",
        "where",
        "which",
        "this",
        "that",
        "have",
        "has",
        "will",
        "can",
        "do",
        "does",
        "and",
        "of",
        "to",
        "for",
        "with",
        "not",
        "tell",
        "me",
        "my",
        "we",
        "our",
        "it",
        "they",
    ]
)
# Not \w: it does not count Devanagari vowel signs (matras) as part of a word.
WORD = re.compile(r"[^\s\d.,!?।;:'\"()\[\]{}<>/-]+")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


@cache
def scheme_names() -> tuple[str, ...]:
    names: list[str] = list(SCHEME_NICKNAMES)
    for entry in load_schemes():
        for name in (entry.name_hi, entry.name_en):
            names.append(name)
            names.append(name.split(" (")[0])
    return tuple(sorted({n.casefold() for n in names if n.strip()}, key=len, reverse=True))


def words(text: str) -> list[str]:
    return [w.casefold() for w in WORD.findall(text)]


def sounds_english(text: str) -> bool:
    found = words(text)
    if len(found) < 3:
        return False
    english = sum(1 for w in found if w in ENGLISH_WORDS)
    return english >= 2 and english / len(found) >= 0.3


def has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def say_guard(text_hi: str, user_text: str | None) -> list[str]:
    problems: list[str] = []
    folded = text_hi.casefold()
    if not has_devanagari(text_hi):
        problems.append("not in Devanagari")
    if len(text_hi.split()) > MAX_SAY_WORDS:
        problems.append(f"more than {MAX_SAY_WORDS} words")
    if any(ch.isdecimal() for ch in text_hi) or any(w in folded for w in MONEY_WORDS):
        problems.append("a number or an amount")
    spoken = set(words(text_hi))
    if any(w in spoken or (" " in w and w in folded) for w in ELIGIBILITY_WORDS):
        problems.append("an eligibility word")
    if any(name in folded for name in scheme_names()):
        problems.append("a scheme name")
    if sounds_english(text_hi) and not sounds_english(user_text or ""):
        problems.append("English when the user spoke Hindi")
    return problems


def say_en_guard(text_en: str | None) -> list[str]:
    """The English half of a spoken line: same rules, in English."""
    if not text_en:
        return ["no English line"]
    problems = []
    folded = text_en.casefold()
    if has_devanagari(text_en):
        problems.append("the English line is not in English")
    if len(text_en.split()) > MAX_SAY_WORDS:
        problems.append(f"more than {MAX_SAY_WORDS} words")
    if any(ch.isdecimal() for ch in text_en) or any(w in folded for w in MONEY_WORDS):
        problems.append("a number or an amount")
    if any(w in set(words(text_en)) for w in ("eligible", "qualify", "entitled")):
        problems.append("an eligibility word")
    if any(name in folded for name in scheme_names()):
        problems.append("a scheme name")
    return problems


def know_guard(answer: str, source: str) -> list[str]:
    allowed = {n.replace(",", "") for n in NUMBER.findall(source)}
    unknown = [n for n in NUMBER.findall(answer) if n.replace(",", "") not in allowed]
    return [f"the number {n} is not in the source" for n in unknown]
