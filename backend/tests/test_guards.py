import pytest

from sahayak.agents.guards import know_guard, say_en_guard, say_guard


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
        ("Aapki umar kitni hai?", "not in Devanagari"),
    ],
)
def test_say_guard_rejects(text: str, problem: str) -> None:
    assert problem in say_guard(text, "meri umar chausath hai")


def test_romanised_hindi_is_rejected_because_text_hi_must_be_devanagari() -> None:
    assert "not in Devanagari" in say_guard("Aapko kaun si seva chahiye?", "kuch nahi")


def test_the_english_half_is_checked_too() -> None:
    assert say_en_guard("How old are you?") == []
    assert say_en_guard(None) == ["no English line"]
    assert "the English line is not in English" in say_en_guard("आपकी उम्र?")
    assert "a number or an amount" in say_en_guard("Are you 64 years old?")
    assert "an eligibility word" in say_en_guard("You are eligible.")


def test_know_guard_allows_numbers_in_the_source_only() -> None:
    source = "Pension is Rs 1,000 a month for people aged 60 or more."
    assert know_guard("Sarkari jaankari ke anusaar 1000 rupaye, 60 saal", source) == []
    assert know_guard("1,500 milte hain", source) == ["the number 1,500 is not in the source"]
