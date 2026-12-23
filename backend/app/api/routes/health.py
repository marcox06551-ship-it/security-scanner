"""Health endpoint: GET /api/health."""

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import get_settings
from app.database import engine
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness + database reachability probe."""
    settings = get_settings()
    backend = engine.url.get_backend_name()
    database_ok = True
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - health must answer even if the DB is down
        database_ok = False

    return HealthResponse(
        status="ok" if database_ok else "degraded",
        version=settings.app_version,
        environment=settings.environment,
        database=backend if database_ok else f"{backend} (unreachable)",
        time=datetime.now(timezone.utc),
    )
