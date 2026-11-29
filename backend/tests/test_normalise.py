import re

import pytest

from sahayak.agents.normalise import Masked, normalise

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


def test_a_ten_digit_mobile_number_is_kept() -> None:
    heard = normalise("mobile 9876543210")

    assert heard.text == "mobile 9876543210"
    assert heard.masked == ()
