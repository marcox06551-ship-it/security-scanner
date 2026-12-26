"""Authentication endpoints.

POST /api/auth/signup  — register (Argon2id password hash)
POST /api/auth/login   — get JWT pair
POST /api/auth/refresh — exchange a valid refresh token
POST /api/auth/logout  — revoke the current access + refresh tokens
GET  /api/auth/me      — current profile (authenticated)
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_access_token_payload
from app.database import get_db
from app.schemas import LogoutRequest, RefreshRequest, TokenPair, UserCreate, UserLogin, UserRead
from app.services import audit_service, auth_service
from app.services.auth_service import AuthServiceError, get_current_user_read

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, request: Request, db: Session = Depends(get_db)) -> UserRead:
    """Register a new account (email + password, hashed with Argon2id)."""
    try:
        user = auth_service.register_user(db, payload)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    audit_service.record(
        db,
        user_id=user.id,
        action="auth.registered",
        resource_type="user",
        resource_id=user.id,
        ip_address=client_ip(request),
    )
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)) -> TokenPair:
    """Exchange credentials for a JWT pair (uniform error: no enumeration)."""
    try:
        user = auth_service.authenticate_user(db, payload.email, payload.password)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    audit_service.record(
        db,
        user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        ip_address=client_ip(request),
    )
    return auth_service.issue_token_pair(user)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPair:
    """Exchange a valid, non-revoked refresh token for a fresh token pair."""
    try:
        return auth_service.refresh_tokens(db, payload.refresh_token)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    payload: LogoutRequest | None = None,
    access_payload: dict = Depends(get_access_token_payload),
    db: Session = Depends(get_db),
) -> Response:
    """Revoke the current access token and optional refresh token server-side."""
    auth_service.logout(db, access_payload, payload.refresh_token if payload else None)
    try:
        user_id = int(access_payload.get("sub", 0))
    except (TypeError, ValueError):
        user_id = 0
    if user_id:
        audit_service.record(
            db,
            user_id=user_id,
            action="auth.logout",
            resource_type="user",
            resource_id=user_id,
            ip_address=client_ip(request),
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserRead)
def me(user: UserRead = Depends(get_current_user_read)) -> UserRead:
    """Return the authenticated user's profile."""
    return user
