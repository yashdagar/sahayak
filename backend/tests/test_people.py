from sqlalchemy import select

from sahayak.people.models import PersonRow
from tests.conftest import MakeClient, signup


async def test_signup_creates_the_self_person(make_client: MakeClient) -> None:
    ctx = make_client()
    client = await ctx.__aenter__()
    try:
        await signup(client)
        async with ctx.app.state.db.sessions() as session:
            people = list(await session.scalars(select(PersonRow)))
    finally:
        await ctx.__aexit__()

    assert len(people) == 1
    assert people[0].is_self and people[0].relation == "self"
    assert people[0].display_name_en == "Kamla Devi"
    assert people[0].display_name_hi is None
