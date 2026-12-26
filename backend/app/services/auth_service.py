"""Authentication and user management service."""

import re
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    hash_password,
    needs_rehash,
    verify_password,
)
from app.database import get_db
from app.models import User
from app.repositories import token_repository, user_repository
from app.schemas import TokenPair, UserCreate, UserRead

logger = get_logger(__name__)

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthServiceError(Exception):
    """Domain-level auth failure carrying an HTTP status code."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _validate_email(email: str) -> str:
    normalized = email.strip().lower()
    if not EMAIL_RE.match(normalized):
        raise AuthServiceError("Please provide a valid email address.", 422)
    return normalized


def _validate_password(password: str) -> str:
    if len(password) < 8:
        raise AuthServiceError("Password must be at least 8 characters long.", 422)
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise AuthServiceError("Password must contain both letters and numbers.", 422)
    return password


def register_user(db: Session, user_in: UserCreate) -> User:
    """Create a new user with an Argon2id-hashed password."""
    email = _validate_email(user_in.email)
    _validate_password(user_in.password)
    if user_repository.get_by_email(db, email) is not None:
        raise AuthServiceError("An account with this email already exists.", 409)
    user = User(
        email=email,
        hashed_password=hash_password(user_in.password),
        full_name=(user_in.full_name or "").strip() or None,
    )
    saved = user_repository.add(db, user)
    logger.info("New user registered", extra={"user_id": saved.id, "action": "auth.registered"})
    return saved


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify credentials; identical error for unknown email and bad password."""
    normalized = email.strip().lower()
    user = user_repository.get_by_email(db, normalized)
    if user is None or not verify_password(password, user.hashed_password):
        raise AuthServiceError("Incorrect email or password.", 401)
    if user.disabled:
        raise AuthServiceError("This account has been disabled.", 403)
    # Transparently upgrade legacy PBKDF2 hashes to Argon2id on successful login.
    if needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(password)
        user_repository.save(db, user)
        logger.info("Password hash upgraded to Argon2id", extra={"user_id": user.id})
    return user


def issue_token_pair(user: User) -> TokenPair:
    """Create an access + refresh token pair for the user."""
    return TokenPair(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
    )


def refresh_tokens(db: Session | None, refresh_token: str) -> TokenPair:
    """Exchange a valid, non-revoked refresh token for a new token pair."""
    try:
        payload = decode_refresh_token(refresh_token)
    except TokenError as exc:
        raise AuthServiceError("Invalid or expired refresh token.", 401) from exc
    if db is not None and _is_revoked(db, payload):
        raise AuthServiceError("Invalid or expired refresh token.", 401)
    return TokenPair(
        access_token=create_access_token(payload["sub"]),
        refresh_token=create_refresh_token(payload["sub"]),
    )


def _is_revoked(db: Session, payload: dict[str, Any]) -> bool:
    jti = payload.get("jti")
    if not jti:
        return False
    return token_repository.is_revoked(db, str(jti))


def _revoke_payload(db: Session, payload: dict[str, Any]) -> None:
    jti = payload.get("jti")
    if not jti:
        return
    exp = payload.get("exp")
    expires_at = (
        datetime.fromtimestamp(int(exp), tz=timezone.utc).replace(tzinfo=None)
        if exp
        else datetime.now(timezone.utc).replace(tzinfo=None)
    )
    try:
        subject = int(payload.get("sub", 0))
    except (TypeError, ValueError):
        subject = None
    token_repository.revoke(db, str(jti), subject, expires_at)


def logout(db: Session, access_payload: dict[str, Any], refresh_token: str | None = None) -> None:
    """Revoke the current access token and (when supplied) the refresh token."""
    _revoke_payload(db, access_payload)
    if refresh_token:
        try:
            refresh_payload = decode_refresh_token(refresh_token)
        except TokenError:
            refresh_payload = None
        if refresh_payload and str(refresh_payload.get("sub")) == str(access_payload.get("sub")):
            _revoke_payload(db, refresh_payload)
    db.commit()


def get_access_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict[str, Any]:
    """FastAPI dependency: decode the bearer token without touching the DB."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency: resolve the JWT bearer token to an active user."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    if _is_revoked(db, payload):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has ended. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.") from exc

    user = db.get(User, user_id)
    if user is None or user.disabled:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account not found or disabled.")
    return user


def get_current_user_read(user: User = Depends(get_current_user)) -> UserRead:
    """Dependency returning the serialisable user profile."""
    return UserRead.model_validate(user)
