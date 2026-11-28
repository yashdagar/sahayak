import asyncio
import math
import time
from collections import deque
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status


class SlidingWindowLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = asyncio.Lock()

    async def hit(self, key: str, limit: int, window: float) -> float | None:
        async with self._lock:
            now = self._clock()
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return hits[0] + window - now
            hits.append(now)
            return None

    async def reset(self) -> None:
        async with self._lock:
            self._hits.clear()


def client_ip(request: Request, trusted_hops: int) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and trusted_hops > 0:
        chain = [part.strip() for part in forwarded.split(",") if part.strip()]
        if chain:
            return chain[max(0, len(chain) - trusted_hops)]
    return request.client.host if request.client else "unknown"


def too_many(retry_after: float) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Too many requests. Try again shortly.",
        headers={"Retry-After": str(max(1, math.ceil(retry_after)))},
    )


def rate_limit(scope: str) -> Callable[[Request], Awaitable[None]]:
    async def dependency(request: Request) -> None:
        settings = request.app.state.settings
        limiter: SlidingWindowLimiter = request.app.state.limiter
        key = f"{scope}:{client_ip(request, settings.trusted_proxy_hops)}"
        retry = await limiter.hit(key, settings.auth_rate_limit, settings.auth_rate_window_seconds)
        if retry is not None:
            raise too_many(retry)

    return dependency
