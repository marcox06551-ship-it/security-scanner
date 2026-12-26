"""Audit log endpoint: GET /api/audit-logs (caller-scoped activity feed)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import AuditLogListResponse
from app.services import audit_service
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuditLogListResponse:
    """List the caller's own audit events, newest first."""
    return audit_service.list_activity(db, user.id, offset=offset, limit=limit)
