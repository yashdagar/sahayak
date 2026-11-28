import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth import security
from sahayak.auth.models import RefreshToken, User
from sahayak.core.config import Settings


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


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings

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
        now = datetime.now(UTC)
        record = await self.session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == security.hash_token(raw_token))
        )
        if record is None or _aware(record.expires_at) <= now:
            raise AuthError(401, "Session expired. Please log in again.")
        if record.revoked_at is not None:
            await self._revoke_family(record.family_id, now)
            await self.session.commit()
            raise AuthError(401, "Session expired. Please log in again.")
        user = await self.session.get(User, record.user_id)
        if user is None:
            raise AuthError(401, "Session expired. Please log in again.")
        record.revoked_at = now
        tokens = await self._issue(user, family_id=record.family_id)
        await self.session.commit()
        return tokens

    async def logout(self, raw_token: str) -> None:
        record = await self.session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == security.hash_token(raw_token))
        )
        if record is not None:
            await self._revoke_family(record.family_id, datetime.now(UTC))
            await self.session.commit()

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
        raw = security.new_refresh_token()
        self.session.add(
            RefreshToken(
                user_id=user.id,
                family_id=family_id,
                token_hash=security.hash_token(raw),
                expires_at=datetime.now(UTC) + timedelta(days=self.settings.refresh_token_days),
            )
        )
        access = security.create_access_token(
            user.id,
            self.settings.jwt_secret,
            self.settings.jwt_issuer,
            self.settings.access_token_minutes,
        )
        return IssuedTokens(user, access, raw, self.settings.access_token_minutes * 60)

    async def _revoke_family(self, family_id: str, now: datetime) -> None:
        await self.session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
