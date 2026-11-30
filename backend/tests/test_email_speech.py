import json
from typing import Any

import pytest

from sahayak.auth.email_speech import breakdown, from_speech
from tests.conftest import MakeClient
from tests.scripted import ScriptedModel


@pytest.mark.parametrize(
    ("heard", "email"),
    [
        ("yash dagar 4557 at gmail dot com", "yashdagar4557@gmail.com"),
        ("यश डागर 4557 at gmail dot com", "yashdagar4557@gmail.com"),
        ("यश डागर 4557@gmail.com", "yashdagar4557@gmail.com"),
        ("यश डागर चार पांच पांच सात एट जीमेल डॉट कॉम", "yashdagar4557@gmail.com"),
        ("yash dagar four five five seven at the rate gmail dot com", "yashdagar4557@gmail.com"),
        ("y a s h d a g a r 4 5 5 7 at gmail dot com", "yashdagar4557@gmail.com"),
        ("kamla double five at gmail dot com", "kamla55@gmail.com"),
        ("ramesh dot kumar underscore ek do teen at yahoo dot in", "ramesh.kumar_123@yahoo.in"),
    ],
)
def test_a_spoken_email_is_joined_without_dropping_a_word(heard: str, email: str) -> None:
    assert from_speech(heard) == email


def test_words_that_are_not_an_email_give_nothing() -> None:
    assert from_speech("haan theek hai") is None
    assert from_speech("kamla gmail") is None


def test_the_fixed_breakdown_spells_letters_and_groups_digits() -> None:
    assert breakdown("yash4557@gmail.com") == "y a s h, four five five seven, at, gmail dot com"
    assert breakdown("a.b123456@x.co.in") == (
        "a, dot, b, one two three four, five six, at, x dot co dot in"
    )


def reply(kind: str, result: str | None = None, **fields: str) -> str:
    return json.dumps({"type": kind, "result": result, "fields": fields})


async def understand(make_client: MakeClient, model: ScriptedModel | None, heard: str) -> Any:
    async with make_client(model=model) as client:
        response = await client.post(
            "/api/auth/understand",
            json={"ask": "email", "question": "Your email?", "heard": heard},
        )
    return {"status": response.status_code, **response.json()}


async def test_an_email_the_model_cut_short_is_restored_from_the_words_said(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(reply("result", "4557@gmail.com", name="यश डागर", email="4557@gmail.com"))
    got = await understand(make_client, model, "यश डागर 4557@gmail.com")

    assert got["fields"]["email"] == "yashdagar4557@gmail.com"
    assert got["result"] == "yashdagar4557@gmail.com"


async def test_an_email_the_model_could_not_read_is_read_by_rules(make_client: MakeClient) -> None:
    model = ScriptedModel(reply("unclear"))
    got = await understand(make_client, model, "yashdagar4557 एट gmail डॉट com")

    assert got["type"] == "result" and got["result"] == "yashdagar4557@gmail.com"


async def test_an_email_is_still_read_when_no_model_answers(make_client: MakeClient) -> None:
    got = await understand(make_client, None, "kamla at gmail dot com")

    assert got["status"] == 200 and got["result"] == "kamla@gmail.com"


async def say(make_client: MakeClient, model: ScriptedModel | None, email: str) -> str:
    async with make_client(model=model) as client:
        response = await client.post("/api/auth/say-email", json={"email": email})
    assert response.status_code == 200
    return str(response.json()["spoken"])


async def test_the_model_breakdown_is_used_when_it_reads_back_to_the_same_email(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(
        json.dumps({"spoken": "yash dagar, four five five seven, at, gmail dot com"})
    )

    assert await say(make_client, model, "yashdagar4557@gmail.com") == (
        "yash dagar, four five five seven, at, gmail dot com"
    )


async def test_a_model_breakdown_that_changes_the_email_is_replaced_by_the_fixed_one(
    make_client: MakeClient,
) -> None:
    model = ScriptedModel(
        json.dumps({"spoken": "yash dagar, four five five eight, at, gmail dot com"})
    )

    assert await say(make_client, model, "yashdagar4557@gmail.com") == (
        "y a s h d a g a r, four five five seven, at, gmail dot com"
    )


async def test_the_fixed_breakdown_is_used_when_no_model_answers(make_client: MakeClient) -> None:
    assert await say(make_client, None, "kamla@gmail.com") == "k a m l a, at, gmail dot com"
