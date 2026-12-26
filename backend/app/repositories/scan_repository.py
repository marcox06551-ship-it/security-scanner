"""Scan record repository (dashboard aggregates over existing scan history)."""

from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import ScanRecord


def count_for_user(db: Session, user_id: int) -> int:
    return int(
        db.query(func.count(ScanRecord.id)).filter(ScanRecord.user_id == user_id).scalar() or 0
    )


def count_findings_for_user(db: Session, user_id: int) -> int:
    """Count actual finding items stored in the user's scan reports.

    In Phase 1 a "finding" is one recommendation entry produced by the
    existing scanner engine and stored in `scans.report`. No synthetic
    findings are generated.
    """
    rows = db.query(ScanRecord.report).filter(ScanRecord.user_id == user_id).all()
    total = 0
    for (report,) in rows:
        if isinstance(report, dict):
            recommendations = report.get("recommendations")
            if isinstance(recommendations, list):
                total += len(recommendations)
    return total


def latest_created_at(db: Session, user_id: int) -> datetime | None:
    return (
        db.query(func.max(ScanRecord.created_at))
        .filter(ScanRecord.user_id == user_id)
        .scalar()
    )
