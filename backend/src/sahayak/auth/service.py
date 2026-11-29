import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth import security
from sahayak.auth.models import User
from sahayak.auth.sessions import RefreshSessions, SessionExpired
from sahayak.core.config import Settings
from sahayak.people.models import PersonRow


class AuthError(Exception):
    def __init__(self, status: int, detail: str | list[str]) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail


@dataclass
class IssuedTokens:
    user: User
    access_token: str
    refresh_token: str
    expires_in: int


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def self_person(user: User) -> PersonRow:
    return PersonRow(account_id=user.id, display_name_en=user.name, relation="self", is_self=True)


class AuthService:
    def __init__(
        self, session: AsyncSession, settings: Settings, sessions: RefreshSessions
    ) -> None:
        self.session = session
        self.settings = settings
        self.sessions = sessions

    async def signup(self, name: str, email: str, password: str) -> IssuedTokens:
        problems = security.password_problems(password, email)
        if problems:
            raise AuthError(422, problems)
        user = User(name=name, email=email, password_hash=security.hash_password(password))
        self.session.add(user)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            await self.session.rollback()
            raise AuthError(409, "An account with this email already exists.") from exc
        self.session.add(self_person(user))
        tokens = await self._issue(user, family_id=str(uuid.uuid4()))
        await self.session.commit()
        return tokens

    async def login(self, email: str, password: str) -> IssuedTokens:
        now = datetime.now(UTC)
        user = await self.session.scalar(select(User).where(User.email == email))
        if user and user.locked_until and _aware(user.locked_until) > now:
            security.verify_password(None, password)
            raise AuthError(423, "Too many failed attempts. Try again later.")
        if not security.verify_password(user.password_hash if user else None, password) or not user:
            if user:
                user.failed_logins += 1
                if user.failed_logins >= self.settings.login_max_failures:
                    user.locked_until = now + timedelta(minutes=self.settings.lockout_minutes)
                    user.failed_logins = 0
                await self.session.commit()
            raise AuthError(401, "Email or password is incorrect.")
        user.failed_logins = 0
        user.locked_until = None
        if security.needs_rehash(user.password_hash):
            user.password_hash = security.hash_password(password)
        tokens = await self._issue(user, family_id=str(uuid.uuid4()))
        await self.session.commit()
        return tokens

    async def refresh(self, raw_token: str) -> IssuedTokens:
        try:
            info = await self.sessions.rotate(raw_token)
        except SessionExpired:
            raise AuthError(401, "Session expired. Please log in again.") from None
        user = await self.session.get(User, info.user_id)
        if user is None:
            await self.sessions.revoke_family(info.family_id)
            raise AuthError(401, "Session expired. Please log in again.")
        return await self._issue(user, family_id=info.family_id)

    def _reset_key(self, raw: str) -> str:
        return f"pwreset:{security.hash_token(raw)}"

    async def start_reset(self, email: str) -> tuple[User, str] | None:
        user = await self.session.scalar(select(User).where(User.email == email))
        if user is None:
            return None
        raw = secrets.token_urlsafe(32)
        seconds = self.settings.reset_token_minutes * 60
        await self.sessions.redis.set(self._reset_key(raw), user.id, ex=seconds)
        return user, raw

    async def reset_password(self, raw: str, password: str) -> IssuedTokens:
        expired = AuthError(400, "This reset link has expired. Ask for a new one.")
        key = self._reset_key(raw)
        user_id = await self.sessions.redis.get(key)
        user = await self.session.get(User, str(user_id)) if user_id else None
        if user is None:
            raise expired
        problems = security.password_problems(password, user.email)
        if problems:
            raise AuthError(422, problems)
        if await self.sessions.redis.getdel(key) != user_id:
            raise expired
        user.password_hash = security.hash_password(password)
        user.failed_logins = 0
        user.locked_until = None
        tokens = await self._issue(user, family_id=str(uuid.uuid4()))
        await self.session.commit()
        return tokens

    async def logout(self, raw_token: str) -> None:
        await self.sessions.revoke(raw_token)

    async def user_from_access_token(self, token: str) -> User:
        try:
            user_id = security.decode_access_token(
                token, self.settings.jwt_secret, self.settings.jwt_issuer
            )
        except security.TokenError as exc:
            raise AuthError(401, str(exc)) from exc
        user = await self.session.get(User, user_id)
        if user is None:
            raise AuthError(401, "Invalid or expired token.")
        return user

    async def _issue(self, user: User, family_id: str) -> IssuedTokens:
        raw = await self.sessions.issue(user.id, family_id)
        access = security.create_access_token(
            user.id,
            self.settings.jwt_secret,
            self.settings.jwt_issuer,
            self.settings.access_token_minutes,
        )
        return IssuedTokens(user, access, raw, self.settings.access_token_minutes * 60)
