import pytest

from sahayak.agents.guards import know_guard, say_guard


def test_a_short_plain_hindi_question_passes() -> None:
    assert say_guard("आप अपनी उम्र बताइए?", "pata nahi") == []


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (" ".join(["शब्द"] * 26), "more than 25 words"),
        ("आपकी उम्र 64 है?", "a number or an amount"),
        ("हज़ार रुपये मिलते हैं", "a number or an amount"),
        ("₹ kitne chahiye", "a number or an amount"),
        ("aapko pension milegi", "an eligibility word"),
        ("आप योग्य हैं", "an eligibility word"),
        ("Aap paatra hain", "an eligibility word"),
        ("विधवा पेंशन के बारे में बताइए", "a scheme name"),
        ("budhapa pension ke liye", "a scheme name"),
        ("What is your age, please tell me?", "English when the user spoke Hindi"),
    ],
)
def test_say_guard_rejects(text: str, problem: str) -> None:
    assert problem in say_guard(text, "meri umar chausath hai")


def test_english_is_fine_when_the_user_spoke_english() -> None:
    assert say_guard("What is your age, please tell me?", "I am not sure what you are asking") == []


def test_know_guard_allows_numbers_in_the_source_only() -> None:
    source = "Pension is Rs 1,000 a month for people aged 60 or more."
    assert know_guard("Sarkari jaankari ke anusaar 1000 rupaye, 60 saal", source) == []
    assert know_guard("1,500 milte hain", source) == ["the number 1,500 is not in the source"]
