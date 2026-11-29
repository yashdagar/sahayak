import pytest
from fastapi import HTTPException

from sahayak.dialog.events import Event
from sahayak.dialog.models import Conversation
from sahayak.dialog.routes import record_events
from tests.conftest import MakeClient, bearer, new_conversation


async def test_a_turn_that_collides_with_another_answers_409(make_client: MakeClient) -> None:
    context = make_client()
    async with context as client:
        cid = await new_conversation(client, await bearer(client))
        async with context.app.state.db.sessions() as session:
            stale = await session.get(Conversation, cid)
            assert stale is not None
            stale.last_seq = 0

            with pytest.raises(HTTPException) as raised:
                await record_events(session, stale, [Event(type="agent.speaking", payload={})])

    assert raised.value.status_code == 409
