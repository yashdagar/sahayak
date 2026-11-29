"""The commit guard: a fact is committed only when the user's own words were a yes.

This does not understand the turn; the model still picks the tool. It only refuses to act on a
`confirm(yes)` the user did not say (a model will return "yes" for "mahine ke teen hazaar").
"""

import re
import unicodedata

YES_WORDS = frozenset(
    [
        "haan",
        "haa",
        "han",
        "ha",
        "hau",
        "haanji",
        "hanji",
        "ji",
        "jee",
        "sahi",
        "theek",
        "thik",
        "bilkul",
        "yes",
        "yeah",
        "ok",
        "okay",
        "correct",
        "right",
        "sure",
        "yep",
        "yup",
        "exactly",
        "absolutely",
        "true",
        "हाँ",
        "हां",
        "हा",
        "जी",
        "सही",
        "ठीक",
        "बिल्कुल",
        "बिलकुल",
    ]
)
NO_WORDS = frozenset(
    [
        "nahi",
        "nahin",
        "nahee",
        "nhi",
        "nai",
        "galat",
        "no",
        "nope",
        "wrong",
        "नहीं",
        "नही",
        "नहि",
        "गलत",
    ]
)
# Phrases built from "no" words that mean yes. "na" alone is a tag word ("theek hai na").
YES_PHRASES = (
    "koi galti nahi",
    "koi galti nahin",
    "galti nahi",
    "galti nahin",
    "galat nahi",
    "galat nahin",
    "कोई गलती नहीं",
    "गलती नहीं",
    "गलत नहीं",
)
FILLERS = frozenset(["hai", "na", "है", "ना", "to", "toh", "sir", "madam"])
TOKEN = re.compile(r"[^\s.,!?।;:'\"()\[\]{}<>/-]+")


def _clean(text: str | None) -> str:
    return unicodedata.normalize("NFC", (text or "").casefold())


def _tokens(text: str) -> list[str]:
    return TOKEN.findall(text)


def _split(text: str | None) -> tuple[bool, list[str]]:
    clean = _clean(text)
    phrase = False
    for yes_phrase in YES_PHRASES:
        if yes_phrase in clean:
            phrase = True
            clean = clean.replace(yes_phrase, " ")
    return phrase, _tokens(clean)


def said_yes(text: str | None) -> bool:
    phrase, tokens = _split(text)
    affirmed = phrase or any(t in YES_WORDS for t in tokens)
    return affirmed and not any(t in NO_WORDS for t in tokens)


def said_no(text: str | None) -> bool:
    _, tokens = _split(text)
    return any(t in NO_WORDS for t in tokens)


def bare_yes(text: str | None) -> bool:
    """Only a yes: nothing else that could be a new fact or a correction."""
    _, tokens = _split(text)
    return said_yes(text) and all(t in YES_WORDS or t in FILLERS for t in tokens)
