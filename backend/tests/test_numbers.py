import pytest

from sahayak.agents.numbers import WORDS, hint, number_words


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("meri umar chausath saal hai", [("chausath", 64)]),
        ("मेरी उम्र चौंसठ साल है", [("चौंसठ", 64)]),
        ("pachpan", [("pachpan", 55)]),
        ("dhai hazaar", [("dhai hazaar", 2500)]),
        ("mahine ke teen hazaar rupaye", [("teen hazaar", 3000)]),
        ("saadhe teen hazaar", [("saadhe teen hazaar", 3500)]),
        ("paune do sau", [("paune do sau", 175)]),
        ("teen hazaar paanch sau", [("teen hazaar paanch sau", 3500)]),
        ("ek lakh bees hazaar", [("ek lakh bees hazaar", 120000)]),
        ("bata do", []),
        ("ek minute ruko", []),
        ("do teen", []),
    ],
)
def test_number_words(text: str, expected: list[tuple[str, int]]) -> None:
    assert number_words(text) == expected


def test_every_spelling_has_one_value() -> None:
    seen: dict[str, int] = {}
    for value, (latin, devanagari) in WORDS.items():
        for word in (*latin.split(), *devanagari.split()):
            assert seen.setdefault(word, value) == value, word
    assert sorted(WORDS) == list(range(1, 100))


def test_an_everyday_word_is_marked_as_maybe_a_number() -> None:
    assert hint("mere saath chalo") == "Number words heard: saath = 60 (if meant as a number)"
    assert hint("kuch nahi") is None
