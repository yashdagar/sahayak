from typing import Any

import httpx

from sahayak.agents.llm import Message
from sahayak.agents.providers.base import DEFAULT_TIMEOUT, ProviderDown, post_json

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiModel:
    name = "gemini"
    model_env = "GEMINI_MODEL"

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

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        contents = [
            {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
            for m in messages
            if m.role != "system"
        ]
        config: dict[str, Any] = {"temperature": 0}
        if json_schema is not None:
            config["responseMimeType"] = "application/json"
            config["responseJsonSchema"] = json_schema
        body: dict[str, Any] = {"contents": contents, "generationConfig": config}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        data = await post_json(
            self.client,
            self.name,
            GEMINI_URL.format(model=self.model),
            headers={"x-goog-api-key": self.api_key},
            body=body,
            seconds=self.timeout,
            model=self.model,
            model_env=self.model_env,
        )
        try:
            candidates = data["candidates"]
        except (KeyError, TypeError):
            raise ProviderDown(self.name, "response had no candidates") from None
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict))
