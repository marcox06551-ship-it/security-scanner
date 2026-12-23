"""Scan endpoints.

POST   /api/scan         — run a scan (auth required)
POST   /api/scan/save    — run a scan and persist it to history
GET    /api/scans        — list scan history (search + pagination)
GET    /api/scans/stats  — aggregate stats for the profile page
GET    /api/scans/{id}   — full report for one scan
DELETE /api/scans/{id}   — delete a scan record
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.url_validator import URLValidationError, validate_url
from app.database import get_db
from app.models import User
from app.schemas import ScanListResponse, ScanRequest, ScanResponse
from app.services import scan_history_service
from app.services.auth_service import get_current_user
from app.services.scanner_service import ScanError, run_scan

router = APIRouter(tags=["scans"])


def _scan_or_422_502(payload_url: str) -> ScanResponse:
    """Shared scan execution with clean HTTP error mapping."""
    try:
        validate_url(payload_url)
        return run_scan(payload_url)
    except URLValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except ScanError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Scan failed: {exc}") from exc


@router.post("/scan", response_model=ScanResponse, responses={502: {"description": "Target unreachable"}})
def create_scan(payload: ScanRequest, user: User = Depends(get_current_user)) -> ScanResponse:
    """Validate the URL, run the passive checks and return the full report."""
    return _scan_or_422_502(payload.url)


@router.post("/scan/save", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
def create_and_save_scan(
    payload: ScanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Run a scan and persist it to the caller's history in one step."""
    scan = _scan_or_422_502(payload.url)
    scan_history_service.save_scan(db, user, scan)
    return scan


@router.get("/scans", response_model=ScanListResponse)
def list_scans(
    search: str | None = Query(default=None, max_length=200, description="Filter by hostname or URL substring"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanListResponse:
    """List the caller's scans, newest first, optionally filtered by hostname/URL."""
    return scan_history_service.list_scans(db, user.id, search=search, offset=offset, limit=limit)


@router.get("/scans/stats")
def scan_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    """Aggregate statistics across the caller's scan history."""
    return scan_history_service.scan_stats(db, user.id)


@router.get("/scans/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanResponse:
    """Fetch the full stored report for one scan."""
    try:
        return scan_history_service.get_scan_report(db, user.id, scan_id)
    except HTTPException:
        raise
    except Exception as exc:  # corrupted stored report, schema drift, etc.
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Stored scan report is unreadable.") from exc


@router.delete("/scans/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(
    scan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete one scan record owned by the caller."""
    scan_history_service.delete_scan(db, user.id, scan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
