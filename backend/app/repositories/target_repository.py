"""Target and target-scope repository. Every query is scoped by user id."""

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.models import Target, TargetScope


def create(db: Session, target: Target) -> Target:
    db.add(target)
    db.commit()
    db.refresh(target)
    return target


def get_for_user(db: Session, user_id: int, target_id: int) -> Target | None:
    return (
        db.query(Target)
        .options(selectinload(Target.scopes))
        .filter(Target.id == target_id, Target.user_id == user_id)
        .first()
    )


def get_by_normalized_url(db: Session, user_id: int, normalized_url: str) -> Target | None:
    return (
        db.query(Target)
        .filter(Target.user_id == user_id, Target.normalized_url == normalized_url)
        .first()
    )


def list_for_user(
    db: Session,
    user_id: int,
    *,
    search: str | None = None,
    offset: int = 0,
    limit: int = 50,
) -> tuple[list[Target], int]:
    query = db.query(Target).options(selectinload(Target.scopes)).filter(Target.user_id == user_id)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            Target.hostname.ilike(pattern) | Target.name.ilike(pattern) | Target.url.ilike(pattern)
        )
    total = query.count()
    rows = (
        query.order_by(Target.created_at.desc(), Target.id.desc())
        .offset(offset)
        .limit(min(limit, 100))
        .all()
    )
    return rows, total


def count_for_user(db: Session, user_id: int) -> int:
    return int(db.query(func.count(Target.id)).filter(Target.user_id == user_id).scalar() or 0)


def delete(db: Session, target: Target) -> None:
    db.delete(target)
    db.commit()


__all__ = [
    "Target",
    "TargetScope",
    "count_for_user",
    "create",
    "delete",
    "get_by_normalized_url",
    "get_for_user",
    "list_for_user",
]
