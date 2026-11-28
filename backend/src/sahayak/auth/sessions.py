from dataclasses import dataclass

from redis.asyncio import Redis

from sahayak.auth import security


class SessionExpired(Exception):
    pass


@dataclass(frozen=True)
class SessionInfo:
    user_id: str
    family_id: str


class RefreshSessions:
    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self.redis = redis
        self.ttl = ttl_seconds

    @staticmethod
    def _token_key(token_hash: str) -> str:
        return f"rt:{token_hash}"

    @staticmethod
    def _revoked_key(family_id: str) -> str:
        return f"rf:{family_id}:revoked"

    async def issue(self, user_id: str, family_id: str) -> str:
        raw = security.new_refresh_token()
        key = self._token_key(security.hash_token(raw))
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.hset(key, mapping={"user_id": user_id, "family_id": family_id, "used": 0})
            pipe.expire(key, self.ttl)
            await pipe.execute()
        return raw

    async def rotate(self, raw: str) -> SessionInfo:
        key = self._token_key(security.hash_token(raw))
        data = await self.redis.hgetall(key)
        if not data or "user_id" not in data:
            raise SessionExpired
        info = SessionInfo(user_id=str(data["user_id"]), family_id=str(data["family_id"]))
        if await self.redis.exists(self._revoked_key(info.family_id)):
            raise SessionExpired
        uses = await self.redis.hincrby(key, "used", 1)
        if uses > 1:
            await self.revoke_family(info.family_id)
            raise SessionExpired
        return info

    async def revoke(self, raw: str) -> None:
        data = await self.redis.hgetall(self._token_key(security.hash_token(raw)))
        if data and "family_id" in data:
            await self.revoke_family(str(data["family_id"]))

    async def revoke_family(self, family_id: str) -> None:
        await self.redis.set(self._revoked_key(family_id), "1", ex=self.ttl)
