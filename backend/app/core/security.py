"""Password hashing and JWT token helpers.

Uses PBKDF2 via `hashlib.pbkdf2_hmac` from the standard library so the project
has zero native build dependencies while still using a deliberately slow,
salted, iterated KDF. JWT is handled by PyJWT.
"""

import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_PBKDF2_ITERATIONS = 240_000
_PBKDF2_ALGORITHM = "sha256"

TokenType = Literal["access", "refresh"]


class TokenError(Exception):
    """Raised when a JWT cannot be validated."""


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def hash_password(password: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256; returns `pbkdf2$iter$salt$hash`."""
    if not password:
        raise ValueError("Password must not be empty.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGORITHM, password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS
    )
    return f"pbkdf2${_PBKDF2_ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verification of a password against a stored PBKDF2 hash."""
    try:
        scheme, iterations_s, salt, expected_hex = stored.split("$", 3)
    except ValueError:
        logger.warning("Malformed password hash encountered during verification")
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
        "jti": secrets.token_urlsafe(8),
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
