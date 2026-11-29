import logging
from typing import Any

import httpx

logger = logging.getLogger("sahayak.memory")
TIMEOUT = 4.0


class Mem0:
    """Long-term memory on the Mem0 platform. It never blocks or fails a turn."""

    def __init__(self, api_key: str, base_url: str, http: httpx.AsyncClient) -> None:
        self.headers = {"Authorization": f"Token {api_key}"}
        self.base_url = base_url.rstrip("/")
        self.http = http

    async def remember(self, person: str, text: str, meta: dict[str, Any]) -> None:
        body = {
            "messages": [{"role": "user", "content": text}],
            "user_id": person,
            "metadata": meta,
            "infer": False,
        }
        try:
            response = await self.http.post(
                f"{self.base_url}/v1/memories/", json=body, headers=self.headers, timeout=TIMEOUT
            )
            response.raise_for_status()
        except httpx.HTTPError:
            logger.warning("memory.remember_failed")

    async def recall(self, person: str, query: str) -> list[dict[str, Any]]:
        try:
            response = await self.http.post(
                f"{self.base_url}/v1/memories/search/",
                json={"query": query, "user_id": person},
                headers=self.headers,
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            found = response.json()
        except (httpx.HTTPError, ValueError):
            logger.warning("memory.recall_failed")
            return []
        items = found if isinstance(found, list) else found.get("results", [])
        return [m["metadata"] for m in items if isinstance(m, dict) and m.get("metadata")]
