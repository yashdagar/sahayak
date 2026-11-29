from tests.flow import YES
from tests.scheme_talk import (
    AAP_BATAO,
    OLD_AGE,
    at_choice,
    choose,
)


async def test_e_scheme_03_aap_hi_batao_recommends_with_its_reason() -> None:
    t = await at_choice()
    await t.turn(AAP_BATAO, text="aap hi batao")

    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == OLD_AGE
    said = t.last()["hi"]
    assert said.startswith("मेरी सलाह: वृद्धावस्था पेंशन, क्योंकि इसमें पति का मृत्यु प्रमाण पत्र")


async def test_e_scheme_04_both_pensions_cannot_be_taken() -> None:
    t = await at_choice()
    await t.turn(choose(scheme_id="both"), text="dono")

    assert t.state == "scheme.choose"
    said = t.last()["hi"]
    assert "एक ही मिल सकती है" in said and "मेरी सलाह: वृद्धावस्था पेंशन" in said
    assert said.endswith("नंबर बोलिए।")
    assert not t.session.tasks


async def test_the_commit_guard_holds_at_the_confirmation() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(YES, text="mahine ke teen hazaar")

    assert t.state == "scheme.confirm"
    assert t.session.chosen_scheme is None
    assert t.of_type("confirm.refused")
    assert t.last()["expects"] == "yes_no"
