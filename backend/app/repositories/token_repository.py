"""Revoked-token repository (server-side logout support)."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import RevokedToken
from app.models.base import utcnow


def revoke(db: Session, jti: str, user_id: int | None, expires_at: datetime) -> None:
    if db.get(RevokedToken, jti) is not None:
        return
    db.add(RevokedToken(jti=jti, user_id=user_id, expires_at=expires_at))


def is_revoked(db: Session, jti: str) -> bool:
    return db.get(RevokedToken, jti) is not None


def purge_expired(db: Session) -> int:
    deleted = (
        db.query(RevokedToken)
        .filter(RevokedToken.expires_at < utcnow())
        .delete(synchronize_session=False)
    )
    db.commit()
    return int(deleted)
