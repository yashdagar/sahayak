import json
import logging
from typing import Any

import httpx

from sahayak.agents.llm import LanguageModelUnavailable, Message

logger = logging.getLogger("sahayak.llm")
DEFAULT_TIMEOUT = 10.0


class ProviderError(LanguageModelUnavailable):
    def __init__(self, provider: str, detail: str) -> None:
        super().__init__(f"{provider}: {detail}")
        self.provider = provider


class RateLimited(ProviderError):
    def __init__(self, provider: str, retry_after: float | None) -> None:
        super().__init__(provider, "rate limited")
        self.retry_after = retry_after


class ProviderDown(ProviderError):
    pass


class ProviderRejected(ProviderError):
    pass


class ModelNotFound(ProviderRejected):
    def __init__(self, provider: str, model: str, model_env: str) -> None:
        super().__init__(
            provider,
            f"model {model!r} was not found. Set {model_env} to a model this account can use.",
        )
        self.model = model
        self.model_env = model_env


def retry_after_seconds(response: httpx.Response) -> float | None:
    try:
        value = float(response.headers.get("retry-after", ""))
    except ValueError:
        return None
    return value if value >= 0 else None


async def post_json(
    client: httpx.AsyncClient,
    provider: str,
    url: str,
    *,
    headers: dict[str, str],
    body: dict[str, Any],
    seconds: float,
    model: str,
    model_env: str,
) -> Any:
    for attempt in (1, 2):
        try:
            response = await client.post(url, headers=headers, json=body, timeout=seconds)
            break
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            logger.warning(
                "llm.transport_error",
                extra={
                    "fields": {
                        "provider": provider,
                        "attempt": attempt,
                        "error": type(exc).__name__,
                    }
                },
            )
    else:
        raise ProviderDown(provider, "no response after one retry")
    if response.status_code == 429:
        retry_after = retry_after_seconds(response)
        logger.warning(
            "llm.rate_limited",
            extra={"fields": {"provider": provider, "retry_after": retry_after}},
        )
        raise RateLimited(provider, retry_after)
    if response.status_code == 404:
        logger.error(
            "llm.model_not_found",
            extra={"fields": {"provider": provider, "model": model, "env": model_env}},
        )
        raise ModelNotFound(provider, model, model_env)
    if response.status_code >= 500:
        raise ProviderDown(provider, f"status {response.status_code}")
    if response.status_code >= 400:
        raise ProviderRejected(provider, f"status {response.status_code}")
    try:
        return response.json()
    except json.JSONDecodeError:
        raise ProviderDown(provider, "response was not JSON") from None


def schema_instruction(json_schema: dict[str, object]) -> str:
    return (
        "Reply with one JSON object only, no other text. It must match this JSON schema:\n"
        + json.dumps(json_schema, ensure_ascii=False)
    )


class OpenAICompatibleModel:
    name = "openai-compatible"
    url = ""
    model_env = ""

    def __init__(
        self,
        api_key: str,
        *,
        model: str,
        client: httpx.AsyncClient | None = None,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.client = client or httpx.AsyncClient()
        self.timeout = timeout

    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        chat = [{"role": m.role, "content": m.content} for m in messages]
        body: dict[str, Any] = {"model": self.model, "messages": chat, "temperature": 0}
        if json_schema is not None:
            chat.insert(0, {"role": "system", "content": schema_instruction(json_schema)})
            body["response_format"] = {"type": "json_object"}
        data = await post_json(
            self.client,
            self.name,
            self.url,
            headers=self.headers(),
            body=body,
            seconds=self.timeout,
            model=self.model,
            model_env=self.model_env,
        )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise ProviderDown(self.name, "response had no message") from None
        return content if isinstance(content, str) else ""
