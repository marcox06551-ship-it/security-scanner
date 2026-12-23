"""Authentication endpoints: /api/auth/signup, /api/auth/login, /api/auth/refresh, /api/auth/me."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import RefreshRequest, TokenPair, UserCreate, UserLogin, UserRead
from app.services import auth_service
from app.services.auth_service import AuthServiceError, get_current_user_read

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(payload: UserCreate, db: Session = Depends(get_db)) -> UserRead:
    """Register a new account (email + password, hashed with PBKDF2)."""
    try:
        user = auth_service.register_user(db, payload)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenPair:
    """Exchange credentials for a JWT pair (uniform error: no enumeration)."""
    try:
        user = auth_service.authenticate_user(db, payload.email, payload.password)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    return auth_service.issue_token_pair(user)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest) -> TokenPair:
    """Exchange a valid refresh token for a fresh token pair."""
    try:
        return auth_service.refresh_tokens(payload.refresh_token)
    except AuthServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/me", response_model=UserRead)
def me(user: UserRead = Depends(get_current_user_read)) -> UserRead:
    """Return the authenticated user's profile."""
    return user
