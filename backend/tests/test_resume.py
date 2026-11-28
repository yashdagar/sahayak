import httpx

from sahayak.dialog.engine import DialogState
from sahayak.dialog.models import Conversation
from sahayak.eligibility.engine import Profile
from tests.conftest import ClientContext, MakeClient, signup
from tests.scripted import ScriptedUnderstander, meaning
from tests.test_forms import DETAILS, KAMLA, NOW


async def session_for(
    client: httpx.AsyncClient, email: str = "kamla@example.com"
) -> dict[str, str]:
    token = (await signup(client, email=email)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def start(client: httpx.AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/api/conversations", headers=headers)
    return str(response.json()["conversation"]["id"])


async def with_profile(ctx: ClientContext, cid: str) -> None:
    async with ctx.app.state.db.sessions() as session:
        conversation = await session.get(Conversation, cid)
        assert conversation is not None
        conversation.state = DialogState(profile=Profile.model_validate(KAMLA)).model_dump(
            mode="json"
        )
        await session.commit()


async def test_a_new_user_has_no_current_conversation(make_client: MakeClient) -> None:
    async with make_client() as client:
        headers = await session_for(client)
        response = await client.get("/api/conversations/current", headers=headers)

    assert response.status_code == 404
    assert response.json()["detail_hi"]


async def test_the_open_conversation_comes_back_with_its_history(make_client: MakeClient) -> None:
    understander = ScriptedUnderstander({"meri umar 64 hai": meaning(age=64)})
    async with make_client(understander=understander) as client:
        headers = await session_for(client)
        cid = await start(client, headers)
        await client.post(
            f"/api/conversations/{cid}/turns", json={"text": "meri umar 64 hai"}, headers=headers
        )
        response = await client.get("/api/conversations/current", headers=headers)

    body = response.json()
    assert response.status_code == 200
    assert body["conversation"]["id"] == cid
    assert body["application"] is None
    assert [e["seq"] for e in body["events"]] == list(
        range(1, body["conversation"]["last_seq"] + 1)
    )


async def test_the_most_recent_conversation_wins(make_client: MakeClient) -> None:
    async with make_client() as client:
        headers = await session_for(client)
        await start(client, headers)
        newer = await start(client, headers)
        response = await client.get("/api/conversations/current", headers=headers)

    assert response.json()["conversation"]["id"] == newer


async def test_an_application_in_progress_is_included(make_client: MakeClient) -> None:
    ctx = make_client()
    client = await ctx.__aenter__()
    try:
        ctx.app.state.clock = lambda: NOW
        headers = await session_for(client)
        cid = await start(client, headers)
        await with_profile(ctx, cid)
        base = f"/api/conversations/{cid}/application"
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        response = await client.get("/api/conversations/current", headers=headers)
    finally:
        await ctx.__aexit__()

    assert response.json()["application"]["status"] == "review"


async def test_someone_elses_conversation_is_never_returned(make_client: MakeClient) -> None:
    async with make_client() as client:
        kamla = await session_for(client)
        await start(client, kamla)
        ramesh = await session_for(client, email="ramesh@example.com")
        response = await client.get("/api/conversations/current", headers=ramesh)

    assert response.status_code == 404
