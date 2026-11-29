import hashlib
import json
import re

from redis.asyncio import Redis
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from sahayak.core.middleware import _send_json

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}
EXEMPT_PREFIXES = ("/api/auth/", "/api/speech/", "/api/mockgov/")
KEY_PATTERN = re.compile(r"[A-Za-z0-9_-]{8,128}")
PENDING_SECONDS = 60
KEEP_SECONDS = 24 * 3600


def _digest(*parts: bytes) -> str:
    h = hashlib.sha256()
    for part in parts:
        h.update(part)
        h.update(b"\x00")
    return h.hexdigest()


def requires_key(scope: Scope) -> bool:
    path: str = scope["path"]
    return (
        scope["method"] in MUTATING
        and path.startswith("/api/")
        and not path.startswith(EXEMPT_PREFIXES)
    )


class IdempotencyMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not requires_key(scope):
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        key = headers.get(b"idempotency-key", b"").decode("latin-1")
        if not KEY_PATTERN.fullmatch(key):
            await _send_json(
                send,
                400,
                {
                    "detail": "Send an Idempotency-Key header (8 to 128 letters, digits, - or _).",
                    "code": "idempotency_key_required",
                },
                [],
            )
            return

        body = b""
        more = True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                await self.app(scope, receive, send)
                return
            body += message.get("body", b"")
            more = message.get("more_body", False)

        redis: Redis = scope["app"].state.redis
        owner = _digest(headers.get(b"authorization", b""))
        name = f"idem:{owner}:{key}"
        fingerprint = _digest(scope["method"].encode(), scope["path"].encode(), body)
        claimed = await redis.set(
            name, json.dumps({"state": "pending", "fp": fingerprint}), nx=True, ex=PENDING_SECONDS
        )
        if not claimed:
            existing = await redis.get(name)
            await self._answer_existing(
                send, None if existing is None else str(existing), fingerprint
            )
            return

        sent_body = False

        async def replay_receive() -> Message:
            nonlocal sent_body
            if not sent_body:
                sent_body = True
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        status = 500
        response_headers: list[tuple[bytes, bytes]] = []
        chunks: list[bytes] = []

        async def capture(message: Message) -> None:
            nonlocal status, response_headers
            if message["type"] == "http.response.start":
                status = message["status"]
                response_headers = list(message.get("headers", []))
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))
            await send(message)

        try:
            await self.app(scope, replay_receive, capture)
        except Exception:
            await redis.delete(name)
            raise
        if status >= 500:
            await redis.delete(name)
            return
        content_type = next(
            (v.decode() for k, v in response_headers if k.lower() == b"content-type"),
            "application/json",
        )
        record = {
            "state": "done",
            "fp": fingerprint,
            "status": status,
            "content_type": content_type,
            "body": b"".join(chunks).decode("utf-8", errors="replace"),
        }
        await redis.set(name, json.dumps(record), ex=KEEP_SECONDS)

    @staticmethod
    async def _answer_existing(send: Send, raw: str | None, fingerprint: str) -> None:
        record = json.loads(raw) if raw else {"state": "pending", "fp": fingerprint}
        if record["fp"] != fingerprint:
            await _send_json(
                send,
                422,
                {
                    "detail": "This Idempotency-Key was already used for a different request.",
                    "code": "idempotency_key_reused",
                },
                [],
            )
            return
        if record["state"] != "done":
            await _send_json(
                send,
                409,
                {
                    "detail": "The same request is still being processed.",
                    "code": "idempotency_in_progress",
                },
                [(b"retry-after", b"1")],
            )
            return
        payload = record["body"].encode()
        await send(
            {
                "type": "http.response.start",
                "status": record["status"],
                "headers": [
                    (b"content-type", record["content_type"].encode()),
                    (b"content-length", str(len(payload)).encode()),
                    (b"idempotent-replayed", b"true"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": payload})
