"""Scan history persistence service (per-user, scoped queries)."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models import ScanRecord, User
from app.schemas import ScanListResponse, ScanListItem, ScanResponse

logger = get_logger(__name__)


def save_scan(db: Session, user: User, scan: ScanResponse) -> ScanRecord:
    """Persist a completed scan report for the user."""
    record = ScanRecord(
        user_id=user.id,
        url=scan.url,
        normalized_url=scan.normalized_url,
        hostname=scan.hostname,
        security_score=scan.security_score,
        rating=scan.rating,
        https_status=scan.https.status,
        headers_status=scan.headers.status,
        cookies_status=scan.cookies.status,
        tls_status=scan.ssl_tls.status,
        response_time_ms=scan.http_analysis.response_time_ms,
        scan_duration_ms=scan.scan_duration_ms,
        report=scan.model_dump(mode="json"),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    scan.id = record.id  # expose the saved record id to the caller/frontend
    logger.info("Saved scan #%s for user %s (%s, score %s)", record.id, user.email, record.hostname, record.security_score)
    return record


def list_scans(
    db: Session,
    user_id: int,
    *,
    search: str | None = None,
    offset: int = 0,
    limit: int = 20,
) -> ScanListResponse:
    """List the user's scans, newest first, optionally filtered by hostname/URL."""
    query = db.query(ScanRecord).filter(ScanRecord.user_id == user_id)
    total = query.count()
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(ScanRecord.hostname.ilike(pattern) | ScanRecord.url.ilike(pattern))
    rows = query.order_by(ScanRecord.created_at.desc()).offset(offset).limit(min(limit, 100)).all()
    return ScanListResponse(items=[ScanListItem.model_validate(row) for row in rows], total=total)


def get_scan(db: Session, user_id: int, scan_id: int) -> ScanRecord:
    """Fetch one scan owned by the user (404 otherwise — no ownership leaks)."""
    record = db.query(ScanRecord).filter(ScanRecord.id == scan_id, ScanRecord.user_id == user_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return record


def get_scan_report(db: Session, user_id: int, scan_id: int) -> ScanResponse:
    """Fetch one scan and rebuild the full report model."""
    record = get_scan(db, user_id, scan_id)
    return ScanResponse.model_validate(record.report)


def delete_scan(db: Session, user_id: int, scan_id: int) -> None:
    """Delete one scan owned by the user."""
    record = get_scan(db, user_id, scan_id)
    db.delete(record)
    db.commit()


def scan_stats(db: Session, user_id: int) -> dict[str, Any]:
    """Aggregate stats for the profile page."""
    row = (
        db.query(
            func.count(ScanRecord.id),
            func.avg(ScanRecord.security_score),
            func.max(ScanRecord.security_score),
        )
        .filter(ScanRecord.user_id == user_id)
        .one()
    )
    total, average, best = row
    return {
        "total_scans": int(total or 0),
        "average_score": round(float(average)) if average is not None else None,
        "best_score": int(best) if best is not None else None,
    }
