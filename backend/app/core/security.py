"""Password hashing and JWT token helpers.

Passwords are hashed with **Argon2id** via `argon2-cffi`. Legacy PBKDF2 hashes
created by SecureScan 1.x remain verifiable so existing accounts keep working;
they are upgraded to Argon2id on the next successful login (`needs_rehash`).
JWT is handled by PyJWT.
"""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Argon2id with the library's OWASP-aligned defaults
# (time_cost=3, memory_cost=64 MiB, parallelism=4, 32-byte hash, 16-byte salt).
_argon2 = PasswordHasher(type=Type.ID)

_PBKDF2_ITERATIONS = 240_000
_PBKDF2_ALGORITHM = "sha256"

TokenType = Literal["access", "refresh"]


class TokenError(Exception):
    """Raised when a JWT cannot be validated."""


# ---------------------------------------------------------------------------
# Password hashing (Argon2id, legacy PBKDF2 verification)
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    """Hash a password with Argon2id (PHC string format `$argon2id$...`)."""
    if not password:
        raise ValueError("Password must not be empty.")
    return _argon2.hash(password)


def _verify_legacy_pbkdf2(password: str, stored: str) -> bool:
    """Verify a password against a SecureScan 1.x PBKDF2 hash."""
    try:
        scheme, iterations_s, salt, expected_hex = stored.split("$", 3)
    except ValueError:
        return False
    if scheme != "pbkdf2" or not iterations_s.isdigit():
        return False
    digest = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations_s),
    )
    return hmac.compare_digest(digest.hex(), expected_hex)


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verification against an Argon2id or legacy PBKDF2 hash."""
    if not password or not stored:
        return False
    if stored.startswith("$argon2"):
        try:
            return _argon2.verify(stored, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
    if stored.startswith("pbkdf2$"):
        return _verify_legacy_pbkdf2(password, stored)
    logger.warning("Unrecognised password hash format encountered during verification")
    return False


def needs_rehash(stored: str) -> bool:
    """Return True when a stored hash should be upgraded to current parameters."""
    if not stored:
        return True
    if not stored.startswith("$argon2"):
        return True
    try:
        return _argon2.check_needs_rehash(stored)
    except InvalidHashError:
        return True


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def epoch_seconds(now: datetime | None = None) -> int:
    """Return the current time as Unix epoch seconds (used by the rate limiter)."""
    return int((now or datetime.now(timezone.utc)).timestamp())


def create_access_token(subject: str) -> str:
    """Create a short-lived access token for the given user id."""
    return _create_token(subject, "access", minutes=get_settings().access_token_expire_minutes)


def create_refresh_token(subject: str) -> str:
    """Create a long-lived refresh token for the given user id."""
    return _create_token(subject, "refresh", days=get_settings().refresh_token_expire_days)


def _create_token(subject: str, token_type: TokenType, *, minutes: int = 0, days: int = 0) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=minutes, days=days)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": expires,
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Decode and validate a JWT; raises `TokenError` for any problem."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise TokenError("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError("Token is invalid.") from exc

    if payload.get("type") != expected_type:
        raise TokenError(f"Expected a {expected_type} token.")
    subject = payload.get("sub")
    if not subject:
        raise TokenError("Token subject is missing.")
    return payload


def decode_access_token(token: str) -> dict[str, Any]:
    return decode_token(token, "access")


def decode_refresh_token(token: str) -> dict[str, Any]:
    return decode_token(token, "refresh")
