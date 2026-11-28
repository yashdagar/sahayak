import re

import pytest

from sahayak.agents.intake import candidates, question_keys
from sahayak.agents.templates import MissingTemplate, has, lines, pair, resolve
from sahayak.forms.catalog.schema import load_catalog

PLACEHOLDER = re.compile(r"\{(\w+)\}")


def test_hindi_and_english_have_the_same_keys() -> None:
    assert lines("hi").keys() == lines("en").keys()


def test_hindi_and_english_take_the_same_placeholders() -> None:
    for key, hi in lines("hi").items():
        assert set(PLACEHOLDER.findall(hi)) == set(PLACEHOLDER.findall(lines("en")[key])), key


def test_every_pension_question_has_a_question_and_an_example() -> None:
    for key in question_keys(candidates([])):
        assert has(f"ask.{key}") and has(f"ask.{key}.example"), key


def test_every_choice_of_a_pension_question_has_a_readback_line() -> None:
    fields = load_catalog().fields
    for key in question_keys(candidates([])):
        for choice in fields[key].choices:
            assert has(f"fact.{key}.{choice.value}"), (key, choice.value)


def test_a_missing_template_is_an_error_not_a_silent_fallback() -> None:
    with pytest.raises(MissingTemplate):
        pair("no.such.line")


def test_variants_for_someone_else_and_for_a_woman() -> None:
    assert (
        resolve("fact.area_type.rural", other=True, female=True) == "fact.area_type.rural.other.f"
    )
    assert resolve("fact.age", female=True) == "fact.age"
    assert pair("ask.age", other=True) == ("उनकी उम्र कितनी है?", "How old are they?")


def test_every_greeting_ends_with_a_question_in_both_languages() -> None:
    for key in lines("hi"):
        if key.startswith(
            (
                "greet.self_check",
                "greet.choose",
                "welcome.first",
                "welcome.open_application",
                "welcome.resume",
            )
        ):
            hi, en = lines("hi")[key], lines("en")[key]
            assert hi.endswith("?") and en.endswith("?"), key
