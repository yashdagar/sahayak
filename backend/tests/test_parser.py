import pytest

from sahayak.eligibility.schemes import Field
from sahayak.intake.parser import Command, Reply, normalize, parse


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("main 64 saal ki hoon", 64),
        ("मेरी उम्र 64 साल है", 64),
        ("meri umar chausath hai", 64),
        ("उम्र ६४ वर्ष", 64),
        ("I am 70 years old", 70),
    ],
)
def test_age_is_read_from_hindi_hinglish_and_english(text: str, expected: int) -> None:
    assert parse(text).facts["age"] == expected


def test_years_ago_is_not_mistaken_for_age() -> None:
    assert "age" not in parse("mere pati 2 saal pehle guzar gaye").facts
    assert "age" not in parse("20 saal pehle shaadi hui").facts


def test_a_bare_number_is_the_age_when_age_was_asked() -> None:
    assert parse("64", expecting="age").facts == {"age": 64}
    assert parse("64").facts == {}


@pytest.mark.parametrize(
    "text",
    [
        "Mere pati 2 saal pehle guzar gaye",
        "मेरे पति नहीं रहे",
        "main vidhwa hoon",
        "husband ka dehant ho gaya",
    ],
)
def test_a_husbands_death_means_widow_and_woman(text: str) -> None:
    facts = parse(text).facts

    assert facts["marital_status"] == "widow"
    assert facts["gender"] == "female"


def test_a_wifes_death_means_widower_and_man() -> None:
    facts = parse("meri patni guzar gayi").facts

    assert facts["marital_status"] == "widower"
    assert facts["gender"] == "male"


@pytest.mark.parametrize(
    ("text", "gender"),
    [("main gaon mein rehti hoon", "female"), ("मैं खेती करता हूँ", "male")],
)
def test_gender_is_read_from_verb_endings(text: str, gender: str) -> None:
    assert parse(text).facts["gender"] == gender


@pytest.mark.parametrize(
    ("text", "area"),
    [("gaon mein rehte hain", "rural"), ("गाँव में", "rural"), ("shahar mein", "urban")],
)
def test_area(text: str, area: str) -> None:
    assert parse(text).facts["area"] == area


def test_mentioning_both_village_and_town_leaves_area_unknown() -> None:
    assert "area" not in parse("gaon se shahar aaye").facts


@pytest.mark.parametrize(
    ("text", "income"),
    [
        ("mahine ke 3000 rupaye kamati hoon", 36_000),
        ("saal ka 40 hazaar", 40_000),
        ("2 lakh salana aamdani", 200_000),
        ("₹4,500 har mahine", 54_000),
        ("koi kamai nahi", 0),
    ],
)
def test_income_becomes_a_yearly_amount(text: str, income: int) -> None:
    assert parse(text).facts["annual_income"] == income


def test_land_size_is_not_read_as_income() -> None:
    assert "annual_income" not in parse("2 bigha zameen hai").facts


@pytest.mark.parametrize(
    ("text", "owns"),
    [
        ("2 bigha zameen hai", True),
        ("zameen nahi hai", False),
        ("khet pati ke naam hai", False),
        ("ज़मीन बेटे के नाम है", False),
    ],
)
def test_land_counts_only_in_the_users_own_name(text: str, owns: bool) -> None:
    assert parse(text).facts["owns_cultivable_land"] is owns


def test_wanting_a_pension_is_not_getting_one() -> None:
    assert "other_pension" not in parse("pension chahiye").facts


@pytest.mark.parametrize(
    ("text", "field", "value"),
    [
        ("koi pension nahi milti", "other_pension", False),
        ("pension milti hai", "other_pension", True),
        ("hum tax nahi bharte", "income_tax_payer", False),
        ("beta income tax bharta hai", "income_tax_payer", True),
        ("sarkari naukri kisi ki nahi", "government_employee", False),
        ("bhai ki sarkari naukri hai", "government_employee", True),
    ],
)
def test_yes_no_facts_in_a_sentence(text: str, field: Field, value: bool) -> None:
    assert parse(text).facts[field] is value


@pytest.mark.parametrize(("text", "value"), [("haan", True), ("ji", True), ("नहीं", False)])
def test_short_yes_no_answers_the_question_asked(text: str, value: bool) -> None:
    assert parse(text, expecting="other_pension").facts == {"other_pension": value}


def test_yes_to_the_widow_question_records_widow() -> None:
    assert parse("हाँ", expecting="marital_status").facts == {"marital_status": "widow"}


@pytest.mark.parametrize("text", ["pata nahi", "मालूम नहीं", "yaad nahi"])
def test_not_knowing_marks_the_asked_field_unknown(text: str) -> None:
    result = parse(text, expecting="annual_income")

    assert result.unknown == {"annual_income"}
    assert result.facts == {}


@pytest.mark.parametrize(
    ("text", "reply"),
    [
        ("haan sahi hai", Reply.yes),
        ("bilkul", Reply.yes),
        ("nahi", Reply.no),
        ("सही नहीं है", Reply.no),
    ],
)
def test_replies_to_a_readback(text: str, reply: Reply) -> None:
    assert parse(text).reply == reply


@pytest.mark.parametrize(
    ("text", "command"),
    [
        ("ruko", Command.pause),
        ("aage chalo", Command.resume),
        ("band karo", Command.cancel),
        ("phir se bolo", Command.repeat),
    ],
)
def test_spoken_commands(text: str, command: Command) -> None:
    assert parse(text).command == command


def test_a_name_alone_gives_no_facts() -> None:
    assert parse("मेरा नाम कमला है").facts == {}


def test_kamlas_opening_sentence_gives_three_facts() -> None:
    facts = parse("Mere pati 2 saal pehle guzar gaye, koi pension nahi milti").facts

    assert facts == {"marital_status": "widow", "gender": "female", "other_pension": False}


def test_normalize_converts_devanagari_digits_and_thousands_commas() -> None:
    spoken = "आय " + "\u096a\u0966,\u0966\u0966\u0966" + " रुपये"

    assert normalize(spoken) == "आय 40000 रुपये"
