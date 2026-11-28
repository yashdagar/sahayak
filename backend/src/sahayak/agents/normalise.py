import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

MIN_STT_CONFIDENCE = 0.6
AADHAAR_MASK = "[aadhaar]"
OTP_MASK = "[otp]"

SEPARATOR = r"\s?-?\s?"
AADHAAR_LIKE = re.compile(rf"(?<!\d)\d(?:{SEPARATOR}\d){{11,}}(?!\d)")
OTP_LIKE = re.compile(rf"(?<!\d)\d(?:{SEPARATOR}\d){{3,5}}(?!\d)")
SPACES = re.compile(r"\s+")


class Masked(StrEnum):
    aadhaar = "aadhaar"
    otp = "otp"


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
    return AADHAAR_LIKE.sub(AADHAAR_MASK, ascii_digits(text))


def normalise(
    text: str | None, *, expects_otp: bool = False, stt_confidence: float | None = None
) -> NormalisedInput:
    clean = SPACES.sub(" ", ascii_digits(text or "")).strip()
    masked: list[Masked] = []
    clean, aadhaar_hits = AADHAAR_LIKE.subn(AADHAAR_MASK, clean)
    if aadhaar_hits:
        masked.append(Masked.aadhaar)
    if expects_otp:
        clean, otp_hits = OTP_LIKE.subn(OTP_MASK, clean)
        if otp_hits:
            masked.append(Masked.otp)
    reask = None
    if not clean:
        reask = Reask.empty
    elif stt_confidence is not None and stt_confidence < MIN_STT_CONFIDENCE:
        reask = Reask.low_confidence
    return NormalisedInput(text=clean, masked=tuple(masked), reask=reask)
