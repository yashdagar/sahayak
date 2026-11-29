from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import Request

from sahayak.auth import security

DAY_SECONDS = 24 * 3600


def signed_in(request: Request) -> bool:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        return False
    settings = request.app.state.settings
    try:
        security.decode_access_token(token, settings.jwt_secret, settings.jwt_issuer)
    except security.TokenError:
        return False
    return True


def anonymous_budget(
    scope: str, unavailable: Callable[[], Exception]
) -> Callable[[Request], Awaitable[bool]]:
    async def dependency(request: Request) -> bool:
        if signed_in(request):
            return True
        settings = request.app.state.settings
        redis = request.app.state.redis
        key = f"budget:{scope}:{datetime.now(UTC):%Y%m%d}"
        used = int(await redis.incr(key))
        if used == 1:
            await redis.expire(key, 2 * DAY_SECONDS)
        if used > settings.anonymous_daily_budget:
            raise unavailable()
        return False

    return dependency
