"""Target management service.

Registering a target ONLY validates and stores it. It never connects to the
target, never runs a scan and never resolves beyond the strict DNS safety
check in `url_validator.validate_target_url`.
"""

import re

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.core.url_validator import URLValidationError, validate_target_url
from app.models import Target, TargetScope, User
from app.repositories import target_repository
from app.schemas import TargetCreate, TargetListResponse, TargetRead

logger = get_logger(__name__)

_MAX_SCOPES = 20
_SAFE_PATH_RE = re.compile(r"^/[A-Za-z0-9._~!$&'()*+,;=:@%/\-]*$")


class TargetServiceError(Exception):
    """Domain-level target failure carrying an HTTP status code and code."""

    def __init__(self, message: str, status_code: int = 422, code: str = "target_error") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _normalize_scope_paths(scope_paths: list[str]) -> list[str]:
    cleaned: list[str] = []
    for raw in scope_paths:
        path = (raw or "").strip()
        if not path:
            continue
        if not path.startswith("/"):
            raise TargetServiceError(
                "Scope paths must start with '/'.", 422, "invalid_scope"
            )
        if len(path) > 2048 or ".." in path or not _SAFE_PATH_RE.match(path):
            raise TargetServiceError(
                "Scope paths contain invalid characters.", 422, "invalid_scope"
            )
        if path == "/":
            # Root is already covered by the implicit domain scope.
            continue
        normalized = path.rstrip("/") or "/"
        if normalized not in cleaned:
            cleaned.append(normalized)
    if len(cleaned) > _MAX_SCOPES:
        raise TargetServiceError(
            f"A target can have at most {_MAX_SCOPES} path scopes.", 422, "invalid_scope"
        )
    return cleaned


def create_target(db: Session, user: User, payload: TargetCreate) -> Target:
    """Validate and store a new target for the user. Does NOT scan it."""
    try:
        validated = validate_target_url(payload.url)
    except URLValidationError as exc:
        raise TargetServiceError(str(exc), 422, "invalid_target_url") from exc

    existing = target_repository.get_by_normalized_url(db, user.id, validated.normalized)
    if existing is not None:
        raise TargetServiceError(
            "This target URL is already registered.", 409, "target_exists"
        )

    scope_paths = _normalize_scope_paths(payload.scope_paths)
    name = (payload.name or "").strip() or validated.hostname
    description = (payload.description or "").strip() or None

    target = Target(
        user_id=user.id,
        name=name[:120],
        url=payload.url.strip(),
        normalized_url=validated.normalized,
        hostname=validated.hostname,
        scheme=validated.scheme,
        port=validated.port,
        path=validated.path,
        description=description[:500] if description else None,
    )
    target.scopes.append(TargetScope(scope_type="domain", value=validated.hostname))
    for scope_path in scope_paths:
        target.scopes.append(TargetScope(scope_type="path", value=scope_path))

    saved = target_repository.create(db, target)
    logger.info(
        "Target registered",
        extra={
            "user_id": user.id,
            "resource_type": "target",
            "resource_id": saved.id,
            "action": "target.created",
        },
    )
    return saved


def list_targets(
    db: Session,
    user_id: int,
    *,
    search: str | None = None,
    offset: int = 0,
    limit: int = 50,
) -> TargetListResponse:
    rows, total = target_repository.list_for_user(
        db, user_id, search=search, offset=offset, limit=limit
    )
    return TargetListResponse(
        items=[TargetRead.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_target(db: Session, user_id: int, target_id: int) -> Target:
    target = target_repository.get_for_user(db, user_id, target_id)
    if target is None:
        # 404 (not 403) so cross-user access never reveals that an id exists.
        raise TargetServiceError("Target not found.", 404, "target_not_found")
    return target


def get_target_read(db: Session, user_id: int, target_id: int) -> TargetRead:
    return TargetRead.model_validate(get_target(db, user_id, target_id))


def delete_target(db: Session, user_id: int, target_id: int) -> Target:
    target = get_target(db, user_id, target_id)
    target_repository.delete(db, target)
    logger.info(
        "Target deleted",
        extra={
            "user_id": user_id,
            "resource_type": "target",
            "resource_id": target_id,
            "action": "target.deleted",
        },
    )
    return target
