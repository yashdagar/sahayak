from datetime import datetime

from sahayak.portal.adapter import Captcha, CaptchaRejected, Filed, Receipt, Submission, Timeline
from sahayak.portal.mock import MockPortal, reference_for
from tests.flow import NO, YES
from tests.form_talk import application, at_consent
from tests.scripted import tool_call

ANSWER = "ABCDE"


class LetterPortal(MockPortal):
    def __init__(self) -> None:
        super().__init__()
        self.issued = 0
        self.seen: list[Submission] = []

    def fresh(self) -> Captcha:
        self.issued += 1
        return Captcha(token=f"t{self.issued}", image_url=f"/c/{self.issued}.png", length=5)

    async def captcha(self, scheme_id: str) -> Captcha | None:
        return self.fresh()

    async def submit(self, submission: Submission, now: datetime) -> Receipt:
        self.seen.append(submission)
        if submission.captcha_answer != ANSWER:
            raise CaptchaRejected(self.fresh())
        return Receipt(
            reference=reference_for(submission.form_hash, now), submitted_at=now, simulated=True
        )

    async def status(self, filed: Filed, now: datetime) -> Timeline:
        return await MockPortal().status(filed, now)


async def at_letters() -> tuple[object, LetterPortal]:
    t = await at_consent()
    portal = LetterPortal()
    t.portal = portal
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")
    return t, portal


async def test_a_portal_with_a_captcha_shows_the_picture_before_anything_is_sent() -> None:
    t, portal = await at_letters()

    assert t.state == "submit.captcha"  # type: ignore[attr-defined]
    said = t.last()  # type: ignore[attr-defined]
    assert said["input"]["captcha"] is True
    assert said["input"]["image_url"] == "/c/1.png"
    assert portal.seen == []
    assert application(t).status == "review"  # type: ignore[arg-type]


async def test_the_letters_are_read_by_code_and_never_reach_the_model_or_the_events() -> None:
    t, portal = await at_letters()
    calls = len(t.model.calls)  # type: ignore[attr-defined]
    await t.turn(None, text="a b c d e")  # type: ignore[attr-defined]

    assert len(t.model.calls) == calls  # type: ignore[attr-defined]
    assert portal.seen[-1].captcha_answer == "ABCDE"
    assert "ABCDE" not in " ".join(str(e.payload) for e in t.all_events)  # type: ignore[attr-defined]


async def test_the_right_letters_send_the_form_and_read_the_receipt() -> None:
    t, _ = await at_letters()
    await t.turn(None, text="ABCDE")  # type: ignore[attr-defined]

    assert application(t).status == "submitted"  # type: ignore[arg-type]
    assert t.state == "submit.done"  # type: ignore[attr-defined]
    assert t.session.captcha is None  # type: ignore[attr-defined]


async def test_wrong_letters_show_a_new_picture_and_ask_again() -> None:
    t, portal = await at_letters()
    await t.turn(None, text="WRONG")  # type: ignore[attr-defined]

    said = t.last()  # type: ignore[attr-defined]
    assert t.state == "submit.captcha"  # type: ignore[attr-defined]
    assert said["input"]["image_url"] == "/c/2.png"
    assert "did not match" in said["en"]
    assert application(t).status == "review"  # type: ignore[arg-type]
    assert portal.issued == 2


async def test_saying_not_now_at_the_letters_pauses_with_the_form_saved() -> None:
    t, _ = await at_letters()
    await t.turn(NO)  # type: ignore[attr-defined]

    assert t.state == "paused"  # type: ignore[attr-defined]
    assert application(t).status == "review"  # type: ignore[arg-type]
    assert t.session.captcha is None  # type: ignore[attr-defined]


async def test_trying_again_after_pausing_asks_for_new_letters() -> None:
    t, portal = await at_letters()
    await t.turn(NO)  # type: ignore[attr-defined]
    await t.turn(tool_call("switch_intent", intent="resume"), text="aage")  # type: ignore[attr-defined]
    await t.turn(YES)  # type: ignore[attr-defined]

    assert portal.issued >= 2
