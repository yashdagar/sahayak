import pytest

from sahayak.documents.names import same_person, transliterate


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
