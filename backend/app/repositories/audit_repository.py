"""Audit log repository."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AuditLog


def create(db: Session, log: AuditLog) -> AuditLog:
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_for_user(
    db: Session, user_id: int, *, offset: int = 0, limit: int = 20
) -> tuple[list[AuditLog], int]:
    query = db.query(AuditLog).filter(AuditLog.user_id == user_id)
    total = int(query.count())
    rows = (
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(offset)
        .limit(min(limit, 100))
        .all()
    )
    return rows, total


def count_for_user(db: Session, user_id: int) -> int:
    return int(db.query(func.count(AuditLog.id)).filter(AuditLog.user_id == user_id).scalar() or 0)
