from sqlalchemy import select

from sahayak.dialog.models import ConversationEvent
from sahayak.forms.models import Application
from sahayak.people.directory import DbPeople
from sahayak.people.models import PersonRow
from tests.conftest import MakeClient
from tests.flow import NO, YES, named
from tests.scripted import tool_call
from tests.test_forms import DETAILS, started


def delete() -> str:
    return tool_call("switch_intent", intent="delete_data")


async def test_e_cancel_02_sab_mita_do_asks_before_erasing() -> None:
    t = await named()
    await t.turn(delete(), text="sab mita do")

    assert t.state == "delete.confirm"
    assert "erase everything" in t.last()["en"]
    assert t.last()["expects"] == "yes_no"


async def test_a_yes_erases_the_session_and_ends_the_conversation() -> None:
    t = await named()
    await t.turn(delete(), text="sab mita do")
    await t.turn(YES)

    assert t.state == "cancelled"
    assert t.session.confirmed == {} and t.session.subject is None
    assert t.of_type("data.erased")
    assert "erased" in t.last()["en"]


async def test_a_no_keeps_everything_and_goes_back() -> None:
    t = await named()
    name = t.session.subject
    await t.turn(delete(), text="sab mita do")
    await t.turn(NO)

    assert t.state != "delete.confirm" and t.state != "cancelled"
    assert t.session.subject == name
    assert not t.of_type("data.erased")


async def test_erasing_removes_applications_people_and_events_of_the_account(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        base = f"/api/conversations/{cid}/application"
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        async with ctx.app.state.db.sessions() as session:
            user_id = (
                await session.scalar(select(PersonRow.account_id).where(PersonRow.is_self))
            ) or ""
            session.add(PersonRow(account_id=user_id, relation="mother", display_name_en="Sita"))
            await session.flush()
            await DbPeople(session, user_id).erase(cid)
            await session.commit()
            applications = (await session.scalars(select(Application))).all()
            people = (await session.scalars(select(PersonRow))).all()
            events = (await session.scalars(select(ConversationEvent))).all()
    finally:
        await ctx.__aexit__()

    assert applications == []
    assert [p.relation for p in people] == ["self"]
    assert events == []
