import json
from functools import cache
from pathlib import Path
from typing import Literal

HERE = Path(__file__).parent
Lang = Literal["hi", "en"]
Line = tuple[str, str]
Value = str | int | Line


class MissingTemplate(KeyError):
    pass


@cache
def lines(lang: Lang) -> dict[str, str]:
    data: dict[str, str] = json.loads((HERE / f"{lang}.json").read_text(encoding="utf-8"))
    return data


def has(key: str) -> bool:
    return key in lines("hi")


def resolve(key: str, *, other: bool = False, female: bool = False) -> str:
    candidates = []
    if other and female:
        candidates.append(f"{key}.other.f")
    if other:
        candidates.append(f"{key}.other")
    if female:
        candidates.append(f"{key}.f")
    candidates.append(key)
    for candidate in candidates:
        if has(candidate):
            return candidate
    raise MissingTemplate(key)


def pair(key: str, *, other: bool = False, female: bool = False, **values: Value) -> Line:
    """The Hindi and English line for `key`. A tuple value gives (hindi, english)."""
    key = resolve(key, other=other, female=female)
    hi_values = {k: v[0] if isinstance(v, tuple) else v for k, v in values.items()}
    en_values = {k: v[1] if isinstance(v, tuple) else v for k, v in values.items()}
    return lines("hi")[key].format(**hi_values), lines("en")[key].format(**en_values)


def join(parts: list[str], word: str) -> str:
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + f" {word} " + parts[-1]


def join_pairs(parts: list[Line]) -> Line:
    word_hi, word_en = pair("join.and")
    return join([hi for hi, _ in parts], word_hi), join([en for _, en in parts], word_en)


def rupees(value: int) -> str:
    digits = str(value)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail])
