from sahayak.portal.mock import MockPortal
from tests.flow import NO, YES
from tests.form_talk import application, at_consent
from tests.scripted import tool_call


async def test_e_submit_01_an_unreachable_portal_keeps_the_form_and_offers_a_printout() -> None:
    t = await at_consent()
    t.portal = MockPortal(down=True)
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")

    assert t.state == "submit.fallback"
    assert application(t).status == "review"
    fallback = t.of_type("form.fallback")[-1].payload
    assert fallback["printable_url"].endswith("/application/printable")
    assert "printable" in t.last()["en"]
    assert not t.of_type("form.submitted")


async def test_trying_again_after_the_portal_is_back_submits_the_form() -> None:
    t = await at_consent()
    t.portal = MockPortal(down=True)
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")
    t.portal = MockPortal()
    await t.turn(YES)
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")

    assert application(t).status == "submitted"
    assert t.state == "submit.done"


async def test_not_now_after_a_failed_submit_pauses_with_the_form_saved() -> None:
    t = await at_consent()
    t.portal = MockPortal(down=True)
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")
    await t.turn(NO)

    assert t.state == "paused"
    assert application(t).status == "review"
