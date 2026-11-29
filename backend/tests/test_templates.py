import re

from sahayak.agents.templates import lines

PLACEHOLDER = re.compile(r"\{(\w+)\}")


def test_hindi_and_english_have_the_same_keys() -> None:
    assert lines("hi").keys() == lines("en").keys()


def test_hindi_and_english_take_the_same_placeholders() -> None:
    for key, hi in lines("hi").items():
        assert set(PLACEHOLDER.findall(hi)) == set(PLACEHOLDER.findall(lines("en")[key])), key
