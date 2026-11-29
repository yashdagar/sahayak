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


def test_a_long_number_that_is_not_aadhaar_is_masked_as_a_number() -> None:
    heard = normalise("mobile 98765 43210, khata 12345678901, ifsc SBIN0001234, umar 64")

    assert heard.text == "mobile [number], khata [number], ifsc [ifsc], umar 64"
    assert heard.masked == (Masked.number, Masked.ifsc)
