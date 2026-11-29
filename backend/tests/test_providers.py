import json
from collections.abc import Callable

import httpx
import pytest

from sahayak.agents.llm import Message
from sahayak.agents.providers.base import (
    ProviderRejected,
    RateLimited,
)
from sahayak.agents.providers.chain import AllProvidersUnavailable, ProviderChain
from sahayak.agents.providers.groq import GroqModel
from tests.scripted import ScriptedModel

MESSAGES = [Message(role="system", content="rules"), Message(role="user", content="haan")]
SCHEMA: dict[str, object] = {"type": "object"}
Handler = Callable[[httpx.Request], httpx.Response]


def http(handler: Handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def chat_reply(content: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


async def test_groq_sends_the_key_and_asks_for_json() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return chat_reply('{"tool": "say"}')

    model = GroqModel("gk", model="m", client=http(handler))
    reply = await model.complete(MESSAGES, json_schema=SCHEMA)
    body = json.loads(seen[0].content)

    assert reply == '{"tool": "say"}'
    assert seen[0].url.host == "api.groq.com"
    assert seen[0].headers["authorization"] == "Bearer gk"
    assert body["response_format"] == {"type": "json_object"}
    assert '{"type": "object"}' in body["messages"][0]["content"]
    assert body["messages"][-1] == {"role": "user", "content": "haan"}


async def test_the_chain_falls_back_in_order_on_rate_limits_and_server_errors() -> None:
    groq = ScriptedModel(RateLimited("groq", None), name="groq")
    gemini = ScriptedModel("{}", name="gemini")

    reply = await ProviderChain([groq, gemini]).complete(MESSAGES)

    assert reply == "{}"
    assert [len(m.calls) for m in (groq, gemini)] == [1, 1]


async def test_the_chain_does_not_fall_back_when_a_request_is_rejected() -> None:
    groq = ScriptedModel(ProviderRejected("groq", "status 400"), name="groq")
    gemini = ScriptedModel("{}", name="gemini")

    with pytest.raises(ProviderRejected):
        await ProviderChain([groq, gemini]).complete(MESSAGES)

    assert len(gemini.calls) == 0


async def test_when_every_provider_is_limited_the_chain_says_when_to_retry() -> None:
    clock = Clock()
    groq = ScriptedModel(RateLimited("groq", 12), name="groq")
    gemini = ScriptedModel(RateLimited("gemini", 40), name="gemini")

    with pytest.raises(AllProvidersUnavailable) as unavailable:
        await ProviderChain([groq, gemini], clock=clock).complete(MESSAGES)

    assert unavailable.value.retry_after == 12
