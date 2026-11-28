import re

import pytest

from sahayak.agents.normalise import Masked, Reask, contains_aadhaar, normalise

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")


@pytest.mark.parametrize(
    "spoken",
    [
        "mera aadhaar 123456789012 hai",
        "mera aadhaar 1234 5678 9012 hai",
        "mera aadhaar 1234-5678-9012 hai",
        "mera aadhaar 1234  5678\t9012 hai",
        "mera aadhaar १२३४ ५६७८ ९०१२ hai",
        "number 1 2 3 4 5 6 7 8 9 0 1 2",
    ],
)
def test_a_spoken_aadhaar_number_is_masked_in_any_spacing(spoken: str) -> None:
    heard = normalise(spoken)

    assert "[aadhaar]" in heard.text
    assert heard.masked == (Masked.aadhaar,)
    assert not TWELVE_DIGITS.search(heard.text)


def test_a_longer_digit_run_is_masked_too() -> None:
    assert normalise("12345678901234").text == "[aadhaar]"


def test_a_ten_digit_mobile_number_is_kept() -> None:
    heard = normalise("mobile 9876543210")

    assert heard.text == "mobile 9876543210"
    assert heard.masked == ()


def test_an_otp_is_masked_when_the_state_expects_one() -> None:
    heard = normalise("OTP 482 913 hai", expects_otp=True)

    assert heard.text == "OTP [otp] hai"
    assert heard.masked == (Masked.otp,)


@pytest.mark.parametrize("otp", ["4829", "48291", "482913", "48-29-13"])
def test_four_to_six_digit_otps_are_masked(otp: str) -> None:
    assert normalise(otp, expects_otp=True).text == "[otp]"


def test_short_numbers_are_kept_when_no_otp_is_expected() -> None:
    assert normalise("roz 300, mahine ke 4500").text == "roz 300, mahine ke 4500"


def test_devanagari_digits_become_ascii_and_spaces_collapse() -> None:
    assert normalise("  meri   umar ६४ saal  ").text == "meri umar 64 saal"


@pytest.mark.parametrize("text", [None, "", "   \n "])
def test_empty_text_asks_again(text: str | None) -> None:
    assert normalise(text).reask is Reask.empty


def test_low_speech_confidence_asks_again() -> None:
    assert normalise("haan", stt_confidence=0.55).reask is Reask.low_confidence


def test_speech_at_the_confidence_bar_is_accepted() -> None:
    assert normalise("haan", stt_confidence=0.6).reask is None


def test_contains_aadhaar_sees_devanagari_digits() -> None:
    assert contains_aadhaar("१२३४५६७८९०१२")
