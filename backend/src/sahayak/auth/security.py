import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError

_hasher = PasswordHasher(
    time_cost=3, memory_cost=64 * 1024, parallelism=4, hash_len=32, salt_len=16, type=Type.ID
)
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))

COMMON_PASSWORDS = frozenset(
    {
        "password",
        "password1",
        "password123",
        "12345678",
        "123456789",
        "1234567890",
        "qwerty123",
        "iloveyou",
        "admin123",
        "welcome1",
        "abc12345",
        "india123",
        "sahayak123",
        "letmein1",
        "11111111",
        "00000000",
    }
)


class TokenError(Exception):
    pass


def password_problems(password: str, email: str) -> list[str]:
    problems: list[str] = []
    if len(password) < 8:
        problems.append("Use at least 8 characters.")
    if len(password) > 128:
        problems.append("Use at most 128 characters.")
    if password.lower() in COMMON_PASSWORDS:
        problems.append("This password is too common.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        problems.append("Use at least one letter and one number.")
    local = email.split("@", 1)[0].lower()
    if len(local) >= 4 and local in password.lower():
        problems.append("Do not include your email name in the password.")
    return problems


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return _hasher.verify(password_hash or _DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_access_token(user_id: str, secret: str, issuer: str, minutes: int) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": user_id,
        "iss": issuer,
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(minutes=minutes),
        "type": "access",
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(claims, secret, algorithm="HS256")


def decode_access_token(token: str, secret: str, issuer: str) -> str:
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            issuer=issuer,
            options={"require": ["sub", "exp", "iat", "iss", "type"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Invalid or expired token.") from exc
    if claims.get("type") != "access":
        raise TokenError("Invalid or expired token.")
    return str(claims["sub"])
