import math
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status
from redis.asyncio import Redis


class SlidingWindowLimiter:
    def __init__(self, redis: Redis, clock: Callable[[], float] = time.time) -> None:
        self._redis = redis
        self._clock = clock

    async def hit(self, key: str, limit: int, window: float) -> float | None:
        now = self._clock()
        name = f"rl:{key}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.zremrangebyscore(name, 0, now - window)
            pipe.zcard(name)
            pipe.zrange(name, 0, 0, withscores=True)
            _, count, oldest = await pipe.execute()
        if count >= limit:
            first = float(oldest[0][1]) if oldest else now
            return max(0.0, first + window - now)
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.zadd(name, {f"{now}:{uuid.uuid4().hex}": now})
            pipe.expire(name, math.ceil(window) + 1)
            await pipe.execute()
        return None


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


def rate_limit(
    scope: str, limit_setting: str = "auth_rate_limit"
) -> Callable[[Request], Awaitable[None]]:
    async def dependency(request: Request) -> None:
        settings = request.app.state.settings
        limiter: SlidingWindowLimiter = request.app.state.limiter
        key = f"{scope}:{client_ip(request, settings.trusted_proxy_hops)}"
        limit: int = getattr(settings, limit_setting)
        retry = await limiter.hit(key, limit, settings.auth_rate_window_seconds)
        if retry is not None:
            raise too_many(retry)

    return dependency
