"""Target management endpoints.

POST   /api/targets       — register a target (validation only; NO scan)
GET    /api/targets       — list the caller's targets (search + pagination)
GET    /api/targets/{id}  — view one target
DELETE /api/targets/{id}  — delete one target

All endpoints require authentication and are strictly scoped to the caller.
"""

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import client_ip
from app.core.errors import APIError
from app.database import get_db
from app.models import User
from app.schemas import TargetCreate, TargetListResponse, TargetRead
from app.services import audit_service, target_service
from app.services.auth_service import get_current_user
from app.services.target_service import TargetServiceError

router = APIRouter(prefix="/targets", tags=["targets"])


@router.post("", response_model=TargetRead, status_code=status.HTTP_201_CREATED)
def create_target(
    payload: TargetCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetRead:
    """Validate and register a target URL. This endpoint never starts a scan."""
    try:
        target = target_service.create_target(db, user, payload)
    except TargetServiceError as exc:
        raise APIError(exc.message, status_code=exc.status_code, code=exc.code) from exc
    audit_service.record(
        db,
        user_id=user.id,
        action="target.created",
        resource_type="target",
        resource_id=target.id,
        ip_address=client_ip(request),
        details={"hostname": target.hostname, "normalized_url": target.normalized_url},
    )
    return TargetRead.model_validate(target)


@router.get("", response_model=TargetListResponse)
def list_targets(
    search: str | None = Query(default=None, max_length=200),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetListResponse:
    """List the caller's targets, newest first."""
    return target_service.list_targets(db, user.id, search=search, offset=offset, limit=limit)


@router.get("/{target_id}", response_model=TargetRead)
def get_target(
    target_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TargetRead:
    """Fetch one target owned by the caller (404 otherwise)."""
    try:
        return target_service.get_target_read(db, user.id, target_id)
    except TargetServiceError as exc:
        raise APIError(exc.message, status_code=exc.status_code, code=exc.code) from exc


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_target(
    target_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete one target owned by the caller (404 otherwise)."""
    try:
        target = target_service.delete_target(db, user.id, target_id)
    except TargetServiceError as exc:
        raise APIError(exc.message, status_code=exc.status_code, code=exc.code) from exc
    audit_service.record(
        db,
        user_id=user.id,
        action="target.deleted",
        resource_type="target",
        resource_id=target_id,
        ip_address=client_ip(request),
        details={"hostname": target.hostname},
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
