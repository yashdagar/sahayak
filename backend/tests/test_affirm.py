import pytest

from sahayak.agents.affirm import bare_yes, said_yes


@pytest.mark.parametrize(
    "text",
    [
        "haan theek hai na",
        "haan ji bilkul",
        "koi galti nahi",
        "galat nahi hai",
        "sahi hai",
        "हाँ",
        "हां जी",
        "ji",
        "haan, bas umar 62 hai",
    ],
)
def test_these_are_a_yes(text: str) -> None:
    assert said_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "nahi galat hai",
        "mahine ke teen hazaar rupaye",
        "nahi milti koi pension",
        "नहीं",
        "hmm",
        "",
        None,
        "haan nahi",
    ],
)
def test_these_are_not_a_yes(text: str | None) -> None:
    assert not said_yes(text)


def test_a_bare_yes_carries_nothing_else() -> None:
    assert bare_yes("haan ji")
    assert bare_yes("haan theek hai na")
    assert bare_yes("हाँ")
    assert not bare_yes("haan, bas umar 62 hai")
    assert not bare_yes("haan gaon mein rehti hoon")
