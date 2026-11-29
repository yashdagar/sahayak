import json
from typing import Any

from tests.conftest import MakeClient
from tests.scripted import ScriptedModel


def reply(kind: str, result: str | None = None, **fields: str) -> str:
    return json.dumps({"type": kind, "result": result, "fields": fields})


async def ask(make_client: MakeClient, model: ScriptedModel | None, **body: str) -> dict[str, Any]:
    async with make_client(model=model) as client:
        response = await client.post("/api/auth/understand", json=body)
    return {"status": response.status_code, **response.json()}


async def test_a_value_that_is_not_a_real_email_is_unclear(make_client: MakeClient) -> None:
    model = ScriptedModel(reply("result", "kamla gmail", email="kamla gmail"))
    got = await ask(make_client, model, ask="email", question="Your email?", heard="kamla gmail")

    assert got["type"] == "unclear" and got["result"] is None and got["fields"] == {}


async def test_every_field_in_the_reply_is_returned_not_only_the_one_asked(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(reply("result", "Kamla Devi", name="Kamla Devi", email="kamla@gmail.com"))
    got = await ask(
        make_client,
        model,
        ask="name",
        question="What is your name?",
        heard="mera naam kamla devi hai, email kamla at gmail dot com",
    )

    assert got["result"] == "Kamla Devi"
    assert got["fields"] == {"name": "Kamla Devi", "email": "kamla@gmail.com"}


async def test_no_model_says_understanding_is_unavailable(make_client: MakeClient) -> None:
    got = await ask(make_client, None, ask="yes_no", question="Shall I?", heard="haan")

    assert got["status"] == 503 and got["code"] == "understanding_unavailable"
