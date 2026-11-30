import pytest

from sahayak.documents.names import appears_in, same_person, transliterate


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Kamla Devi", "कमला देवी"),
        ("Smt. Kamla Devi", "Kamla Devi"),
        ("Kamla Devi", "Kamla"),
        ("Ramesh Yadav", "रमेश यादव"),
        ("Kamla  Devi", "kamla devi ji"),
        ("Mohd Rafiq", "Mohammad Rafiq"),
        ("Kamala Devi", "Kamla Devi"),
    ],
)
def test_e_check_03_the_same_person_written_two_ways_matches(a: str, b: str) -> None:
    assert same_person(a, b)


@pytest.mark.parametrize(
    ("a", "b"),
    [("Kamla Devi", "Sunita Devi"), ("Ramesh Yadav", "Suresh Yadav"), ("Kamla Devi", "")],
)
def test_e_check_04_a_different_person_does_not_match(a: str, b: str) -> None:
    assert not same_person(a, b)


def test_hindi_names_are_written_in_latin_letters_without_the_trailing_a() -> None:
    assert transliterate("कमला") == "kamala"
    assert transliterate("राम") == "ram"


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("Kamla Devi", "mera naam Kamla Devi hai"),
        ("Kamla Devi", "मेरा नाम कमला देवी है"),
        ("Kamla Devi", "K A M L A"),
        ("Ramesh Yadav", "रमेश"),
        ("Laxmi", "लक्ष्मी"),
        ("Lakshmi", "लक्ष्मी देवी"),
        ("Gyanwati", "ज्ञानवती"),
        ("Gyan Devi", "ज्ञान देवी"),
    ],
)
def test_a_name_said_by_the_person_is_found_in_their_words(name: str, said: str) -> None:
    assert appears_in(name, said)


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("Ramwati", "nahi, koi pension nahi milti"),
        ("Kamla Devi", "haan theek hai"),
        ("Sunita", "meri umar chausath saal hai"),
    ],
)
def test_a_name_the_model_made_up_is_not_found_in_the_words(name: str, said: str) -> None:
    assert not appears_in(name, said)
