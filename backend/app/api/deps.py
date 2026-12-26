"""Shared API dependencies."""

from app.core.rate_limit_middleware import client_ip
from app.database import get_db
from app.services.auth_service import (
    get_access_token_payload,
    get_current_user,
    get_current_user_read,
)

__all__ = [
    "client_ip",
    "get_access_token_payload",
    "get_current_user",
    "get_current_user_read",
    "get_db",
]
