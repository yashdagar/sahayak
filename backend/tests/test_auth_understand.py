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


async def test_a_choice_question_returns_the_option_picked(make_client: MakeClient) -> None:
    model = ScriptedModel(reply("result", "login"))
    got = await ask(
        make_client, model, ask="start", question="New account or log in?", heard="mera khata hai"
    )

    assert got["type"] == "result" and got["result"] == "login" and got["fields"] == {}


async def test_a_choice_outside_the_options_is_unclear(make_client: MakeClient) -> None:
    model = ScriptedModel(reply("result", "marathi"))
    got = await ask(
        make_client, model, ask="language", question="Hindi or English?", heard="marathi"
    )

    assert got["type"] == "unclear" and got["result"] is None


async def test_a_correction_while_checking_name_and_email_returns_the_new_email(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(reply("result", "kamla.devi@gmail.com", email="kamla.devi@gmail.com"))
    got = await ask(
        make_client,
        model,
        ask="confirm_details",
        question="Your name is Kamla Devi and your email is kamla@gmail.com. Is that right?",
        heard="nahi, email kamla dot devi at gmail dot com hai",
    )

    assert got["type"] == "result"
    assert got["fields"] == {"email": "kamla.devi@gmail.com"}


async def test_after_the_anonymous_daily_budget_understanding_is_unavailable(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(reply("yes"), reply("yes"))
    body = {"ask": "yes_no", "question": "Shall I?", "heard": "haan"}
    async with make_client(model=model, anonymous_daily_budget=1) as client:
        first = await client.post("/api/auth/understand", json=body)
        second = await client.post("/api/auth/understand", json=body)

    assert first.status_code == 200
    assert second.status_code == 503 and second.json()["code"] == "understanding_unavailable"


async def test_an_action_is_only_ever_a_button_that_is_on_the_screen(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(reply("result", "Log out"), reply("result", "Delete everything"))
    body = {
        "ask": "action",
        "question": "What can I help with?",
        "heard": "mujhe bahar nikalna hai",
        "options": ["Log out", "Hear it again"],
    }
    async with make_client(model=model) as client:
        picked = await client.post("/api/auth/understand", json=body)
        invented = await client.post("/api/auth/understand", json=body)

    assert picked.json()["type"] == "result" and picked.json()["result"] == "Log out"
    assert invented.json()["type"] == "unclear"
