import httpx

from tests.conftest import MakeClient, signup
from tests.scripted import ScriptedModel, tool_call


async def session_for(
    client: httpx.AsyncClient, email: str = "kamla@example.com"
) -> dict[str, str]:
    token = (await signup(client, email=email)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def start(client: httpx.AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/api/conversations", headers=headers)
    return str(response.json()["conversation"]["id"])


async def test_the_open_conversation_comes_back_with_its_history(make_client: MakeClient) -> None:
    model = ScriptedModel(tool_call("confirm", answer="yes"))
    async with make_client(model=model) as client:
        headers = await session_for(client)
        cid = await start(client, headers)
        await client.post(f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=headers)
        response = await client.get("/api/conversations/current", headers=headers)

    body = response.json()
    assert response.status_code == 200
    assert body["conversation"]["id"] == cid
    assert body["application"] is None
    assert [e["seq"] for e in body["events"]] == list(
        range(1, body["conversation"]["last_seq"] + 1)
    )


async def test_someone_elses_conversation_is_never_returned(make_client: MakeClient) -> None:
    async with make_client() as client:
        kamla = await session_for(client)
        await start(client, kamla)
        ramesh = await session_for(client, email="ramesh@example.com")
        response = await client.get("/api/conversations/current", headers=ramesh)

    assert response.status_code == 404
