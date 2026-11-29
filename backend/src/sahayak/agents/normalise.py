import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

MIN_STT_CONFIDENCE = 0.6
AADHAAR_MASK = "[aadhaar]"
NUMBER_MASK = "[number]"
IFSC_MASK = "[ifsc]"

SEPARATOR = r"\s?-?\s?"
AADHAAR_LIKE = re.compile(rf"(?<!\d)\d(?:{SEPARATOR}\d){{11,}}(?!\d)")
LONG_NUMBER = re.compile(rf"(?<!\d)\d(?:{SEPARATOR}\d){{8,}}(?!\d)")
IFSC_LIKE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{4}0[A-Za-z0-9]{6}(?![A-Za-z0-9])")
SPACES = re.compile(r"\s+")


class Masked(StrEnum):
    aadhaar = "aadhaar"
    number = "number"
    ifsc = "ifsc"


class Reask(StrEnum):
    empty = "empty"
    low_confidence = "low_confidence"


@dataclass(frozen=True)
class NormalisedInput:
    text: str
    masked: tuple[Masked, ...] = ()
    reask: Reask | None = None


def ascii_digits(text: str) -> str:
    return "".join(str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in text)


def contains_aadhaar(text: str) -> bool:
    return bool(AADHAAR_LIKE.search(ascii_digits(text)))


def mask_aadhaar(text: str) -> str:
    clean = AADHAAR_LIKE.sub(AADHAAR_MASK, ascii_digits(text))
    return IFSC_LIKE.sub(IFSC_MASK, LONG_NUMBER.sub(NUMBER_MASK, clean))


def normalise(text: str | None, *, stt_confidence: float | None = None) -> NormalisedInput:
    clean = SPACES.sub(" ", ascii_digits(text or "")).strip()
    masked: list[Masked] = []
    clean, aadhaar_hits = AADHAAR_LIKE.subn(AADHAAR_MASK, clean)
    if aadhaar_hits:
        masked.append(Masked.aadhaar)
    clean, number_hits = LONG_NUMBER.subn(NUMBER_MASK, clean)
    if number_hits:
        masked.append(Masked.number)
    clean, ifsc_hits = IFSC_LIKE.subn(IFSC_MASK, clean)
    if ifsc_hits:
        masked.append(Masked.ifsc)
    reask = None
    if not clean:
        reask = Reask.empty
    elif stt_confidence is not None and stt_confidence < MIN_STT_CONFIDENCE:
        reask = Reask.low_confidence
    return NormalisedInput(text=clean, masked=tuple(masked), reask=reask)
