from tests.flow import NO, YES, facts
from tests.scheme_talk import (
    KAMLA,
    OLD_AGE,
    WIDOW,
    at_choice,
    statuses,
    talk,
)
from tests.scripted import tool_call


async def test_the_result_event_keeps_the_shape_the_app_and_forms_routes_read() -> None:
    t = await at_choice()

    payload = t.of_type("eligibility.result")[-1].payload
    assert set(payload) == {"results", "closest_scheme_id"}
    assert set(payload["results"][0]) == {
        "scheme_id",
        "name_en",
        "name_hi",
        "status",
        "failed",
        "missing",
        "source_url",
        "benefit_en",
        "benefit_hi",
        "choose_one_of",
    }
    assert payload["results"][0]["choose_one_of"] == [WIDOW]


async def test_only_confirmed_facts_reach_the_rules() -> None:
    t = await talk(*KAMLA[:6], facts(annual_income=30_000), NO, facts(unknown=("annual_income",)))

    assert statuses(t) == {OLD_AGE: "missing_proof", WIDOW: "missing_proof"}


async def test_nothing_fitting_goes_back_to_the_welcome_after_the_reasons() -> None:
    t = await talk(facts(age=30, gender="male", marital_status="married", area_type="urban"), YES)
    await t.turn(tool_call("say", text_hi="ठीक है", purpose="clarify"), text="theek hai")

    assert t.state == "welcome.greet"
    last = t.last()
    assert "किसी और के लिए जानकारी भरनी हो" in last["hi"]
    assert last["hi"].endswith("और किस काम में मदद चाहिए?")
    assert last["expects"] == "open"
