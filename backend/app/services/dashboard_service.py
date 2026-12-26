"""Dashboard metrics service.

Every number comes from stored backend data for the authenticated user.
Nothing is fabricated: no dummy vulnerabilities, no fake scores.
"""

from sqlalchemy.orm import Session

from app.repositories import audit_repository, scan_repository, target_repository
from app.schemas import AuditLogRead, DashboardStats, ScanListItem
from app.services import scan_history_service


def get_dashboard_stats(db: Session, user_id: int) -> DashboardStats:
    target_count = target_repository.count_for_user(db, user_id)
    scan_count = scan_repository.count_for_user(db, user_id)
    finding_count = scan_repository.count_findings_for_user(db, user_id)
    last_scan_at = scan_repository.latest_created_at(db, user_id)

    recent_scans_response = scan_history_service.list_scans(db, user_id, offset=0, limit=5)
    recent_scans = list(recent_scans_response.items)

    audit_rows, _ = audit_repository.list_for_user(db, user_id, offset=0, limit=8)
    recent_activity = [AuditLogRead.model_validate(row) for row in audit_rows]

    return DashboardStats(
        target_count=target_count,
        scan_count=scan_count,
        finding_count=finding_count,
        last_scan_at=last_scan_at,
        recent_scans=[ScanListItem.model_validate(item) for item in recent_scans],
        recent_activity=recent_activity,
    )
