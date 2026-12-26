"""Audit logging service: records security-relevant user actions."""

from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models import AuditLog
from app.repositories import audit_repository
from app.schemas import AuditLogListResponse, AuditLogRead

logger = get_logger(__name__)


def record(
    db: Session,
    *,
    user_id: int,
    action: str,
    resource_type: str | None = None,
    resource_id: str | int | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist one audit event. Never raises into the caller's request path."""
    log = AuditLog(
        user_id=user_id,
        action=action[:64],
        resource_type=resource_type[:32] if resource_type else None,
        resource_id=str(resource_id)[:64] if resource_id is not None else None,
        ip_address=ip_address[:64] if ip_address else None,
        details=details,
    )
    try:
        saved = audit_repository.create(db, log)
    except Exception as exc:  # noqa: BLE001 - audit failure must not break the action
        db.rollback()
        logger.warning("Audit log write failed for action=%s: %s", action, exc.__class__.__name__)
        return log
    logger.info(
        "Audit event recorded",
        extra={
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": log.resource_id,
        },
    )
    return saved


def list_activity(
    db: Session, user_id: int, *, offset: int = 0, limit: int = 20
) -> AuditLogListResponse:
    """List the caller's own audit events, newest first."""
    rows, total = audit_repository.list_for_user(db, user_id, offset=offset, limit=limit)
    return AuditLogListResponse(
        items=[AuditLogRead.model_validate(row) for row in rows], total=total
    )
