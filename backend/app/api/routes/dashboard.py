"""Dashboard metrics endpoint: GET /api/dashboard/stats.

Returns real, user-scoped aggregates only (targets, scans, findings derived
from stored scan reports, recent scans and recent audit activity).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import DashboardStats
from app.services.auth_service import get_current_user
from app.services.dashboard_service import get_dashboard_stats

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def dashboard_stats(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardStats:
    """Aggregate dashboard metrics for the authenticated user."""
    return get_dashboard_stats(db, user.id)
