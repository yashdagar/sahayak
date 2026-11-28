import json
from collections.abc import Callable

import httpx
import pytest

from sahayak.agents.llm import Message
from sahayak.agents.providers.base import (
    ModelNotFound,
    ProviderDown,
    ProviderRejected,
    RateLimited,
)
from sahayak.agents.providers.chain import AllProvidersUnavailable, ProviderChain
from sahayak.agents.providers.gemini import GeminiModel
from sahayak.agents.providers.groq import GroqModel
from sahayak.agents.providers.sarvam import SarvamModel
from sahayak.agents.providers.select import language_model
from sahayak.core.config import Settings
from sahayak.dialog.understanding import DialogView, Extraction, UnderstandingUnavailable
from tests.conftest import MakeClient
from tests.scripted import ScriptedModel
from tests.test_dialog import bearer, new_conversation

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


async def test_gemini_uses_its_native_json_schema_and_system_instruction() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"text": '{"tool": "say"}'}]}}]}
        )

    model = GeminiModel("mk", model="gemini-2.5-flash", client=http(handler))
    reply = await model.complete(MESSAGES, json_schema=SCHEMA)
    body = json.loads(seen[0].content)

    assert reply == '{"tool": "say"}'
    assert seen[0].headers["x-goog-api-key"] == "mk"
    assert body["generationConfig"]["responseJsonSchema"] == SCHEMA
    assert body["systemInstruction"] == {"parts": [{"text": "rules"}]}
    assert body["contents"] == [{"role": "user", "parts": [{"text": "haan"}]}]


Provider = GroqModel | GeminiModel | SarvamModel
PROVIDERS: list[tuple[type[Provider], str, str]] = [
    (GroqModel, "openai/gpt-oss-120b", "https://api.groq.com/openai/v1/chat/completions"),
    (
        GeminiModel,
        "gemini-2.5-flash",
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
    ),
    (SarvamModel, "sarvam-105b", "https://api.sarvam.ai/v1/chat/completions"),
]


@pytest.mark.parametrize(("provider", "model", "url"), PROVIDERS, ids=lambda p: str(p))
async def test_each_provider_posts_to_its_exact_url(
    provider: type[Provider], model: str, url: str
) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if provider is GeminiModel:
            return httpx.Response(200, json={"candidates": []})
        return chat_reply("{}")

    await provider("key", model=model, client=http(handler)).complete(MESSAGES)

    assert [(r.method, str(r.url)) for r in seen] == [("POST", url)]


@pytest.mark.parametrize(
    ("provider", "env"),
    [(GroqModel, "GROQ_MODEL"), (GeminiModel, "GEMINI_MODEL"), (SarvamModel, "SARVAM_MODEL")],
)
async def test_a_missing_model_names_the_model_and_its_env_var_but_never_the_key(
    provider: type[Provider], env: str
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": {"code": "model_not_found"}})

    model = provider("secret-key-123", model="gone-model", client=http(handler))

    with pytest.raises(ModelNotFound) as missing:
        await model.complete(MESSAGES)

    assert "'gone-model'" in str(missing.value)
    assert env in str(missing.value)
    assert "secret-key-123" not in str(missing.value)


async def test_the_chain_does_not_fall_back_when_a_model_is_not_found() -> None:
    groq = GroqModel("gk", model="gone", client=http(lambda _: httpx.Response(404)))
    gemini = ScriptedModel("{}", name="gemini")

    with pytest.raises(ModelNotFound):
        await ProviderChain([groq, gemini]).complete(MESSAGES)

    assert gemini.calls == []


async def test_the_model_env_vars_choose_the_model_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_MODEL", "qwen/qwen3.8-27b")
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return chat_reply("{}")

    settings = Settings(_env_file=None, groq_api_key="g")
    await language_model(settings, http(handler)).complete(MESSAGES)

    assert json.loads(seen[0].content)["model"] == "qwen/qwen3.8-27b"


def test_groq_defaults_to_gpt_oss_120b() -> None:
    assert Settings(_env_file=None).groq_model == "openai/gpt-oss-120b"


async def test_sarvam_sends_its_subscription_key_header() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return chat_reply("{}")

    await SarvamModel("sk", model="sarvam-105b", client=http(handler)).complete(MESSAGES)

    assert seen[0].url.host == "api.sarvam.ai"
    assert seen[0].headers["api-subscription-key"] == "sk"


@pytest.mark.parametrize(
    ("status", "error"), [(429, RateLimited), (503, ProviderDown), (401, ProviderRejected)]
)
async def test_http_status_maps_to_a_provider_error(status: int, error: type[Exception]) -> None:
    model = GroqModel("gk", model="m", client=http(lambda _: httpx.Response(status)))

    with pytest.raises(error):
        await model.complete(MESSAGES)


async def test_a_rate_limit_carries_the_retry_after_seconds() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"retry-after": "7"})

    with pytest.raises(RateLimited) as limited:
        await GroqModel("gk", model="m", client=http(handler)).complete(MESSAGES)

    assert limited.value.retry_after == 7.0


async def test_a_timeout_is_retried_once_on_the_same_provider() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ReadTimeout("slow", request=request)
        return chat_reply("{}")

    reply = await GroqModel("gk", model="m", client=http(handler)).complete(MESSAGES)

    assert reply == "{}"
    assert len(attempts) == 2


async def test_two_timeouts_mean_the_provider_is_down() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(ProviderDown):
        await GroqModel("gk", model="m", client=http(handler)).complete(MESSAGES)


async def test_the_chain_falls_back_in_order_on_rate_limits_and_server_errors() -> None:
    groq = ScriptedModel(RateLimited("groq", None), name="groq")
    gemini = ScriptedModel(ProviderDown("gemini", "status 502"), name="gemini")
    sarvam = ScriptedModel("{}", name="sarvam")

    reply = await ProviderChain([groq, gemini, sarvam]).complete(MESSAGES)

    assert reply == "{}"
    assert [len(m.calls) for m in (groq, gemini, sarvam)] == [1, 1, 1]


async def test_the_chain_uses_the_first_provider_when_it_answers() -> None:
    groq = ScriptedModel("{}", name="groq")
    gemini = ScriptedModel("{}", name="gemini")

    await ProviderChain([groq, gemini]).complete(MESSAGES)

    assert len(gemini.calls) == 0


async def test_the_chain_does_not_fall_back_when_a_request_is_rejected() -> None:
    groq = ScriptedModel(ProviderRejected("groq", "status 400"), name="groq")
    gemini = ScriptedModel("{}", name="gemini")

    with pytest.raises(ProviderRejected):
        await ProviderChain([groq, gemini]).complete(MESSAGES)

    assert len(gemini.calls) == 0


async def test_a_rate_limited_provider_is_skipped_until_its_retry_after_passes() -> None:
    clock = Clock()
    groq = ScriptedModel(RateLimited("groq", 20), "groq-later", name="groq")
    gemini = ScriptedModel("gemini-1", "gemini-2", name="gemini")
    chain = ProviderChain([groq, gemini], clock=clock)

    first = await chain.complete(MESSAGES)
    clock.now += 10
    second = await chain.complete(MESSAGES)
    clock.now += 11
    third = await chain.complete(MESSAGES)

    assert [first, second, third] == ["gemini-1", "gemini-2", "groq-later"]
    assert len(groq.calls) == 2


async def test_when_every_provider_is_limited_the_chain_says_when_to_retry() -> None:
    clock = Clock()
    groq = ScriptedModel(RateLimited("groq", 12), name="groq")
    gemini = ScriptedModel(RateLimited("gemini", 40), name="gemini")

    with pytest.raises(AllProvidersUnavailable) as unavailable:
        await ProviderChain([groq, gemini], clock=clock).complete(MESSAGES)

    assert unavailable.value.retry_after == 12


def test_without_a_model_key_no_language_model_is_built() -> None:
    with pytest.raises(UnderstandingUnavailable, match="LLM key not set"):
        language_model(Settings(_env_file=None))


def test_a_sarvam_key_alone_does_not_turn_the_language_model_on() -> None:
    with pytest.raises(UnderstandingUnavailable):
        language_model(Settings(_env_file=None, sarvam_api_key="sk"))


def test_providers_are_chained_groq_then_gemini_then_sarvam() -> None:
    settings = Settings(_env_file=None, groq_api_key="g", gemini_api_key="m", sarvam_api_key="s")

    assert language_model(settings).names == ["groq", "gemini", "sarvam"]


def test_sarvam_is_left_out_without_its_key() -> None:
    assert language_model(Settings(_env_file=None, gemini_api_key="m")).names == ["gemini"]


class RateLimitedUnderstander:
    async def understand(self, text: str, view: DialogView) -> Extraction:
        raise UnderstandingUnavailable("No language model answered.", retry_after=11.2)


async def test_an_unavailable_model_with_a_retry_time_sends_retry_after(
    make_client: MakeClient,
) -> None:
    async with make_client(understander=RateLimitedUnderstander()) as client:
        headers = await bearer(client)
        cid = await new_conversation(client, headers)
        turn = await client.post(
            f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=headers
        )

    assert turn.status_code == 503
    assert turn.json()["code"] == "understanding_unavailable"
    assert turn.headers["retry-after"] == "12"
