"""SecureScan FastAPI application entrypoint.

Run locally:  uvicorn app.main:app --reload --port 8000  (from backend/)
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import assistant, audit, auth, dashboard, health, scans, targets
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit_middleware import (
    PathRateLimitMiddleware,
    SecurityHeadersMiddleware,
    build_assistant_limiter,
    build_auth_limiter,
    build_scan_limiter,
    build_targets_limiter,
)
from app.core.request_logging import RequestLoggingMiddleware
from app.database import create_tables

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup/shutdown.

    Development: ensure tables exist for convenience (SQLite bootstrap).
    Production: schema is managed by Alembic (`alembic upgrade head`).
    Testing: the test fixtures create the schema explicitly.
    """
    settings = get_settings()
    if settings.environment == "development":
        create_tables()
        logger.info(
            "Startup complete (env=%s, db=%s)",
            settings.environment,
            settings.database_url.split("://")[0],
        )
    elif settings.environment == "production":
        logger.info(
            "Startup complete (env=production, db=%s); schema managed by Alembic",
            settings.database_url.split("://")[0],
        )
    yield
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Web Application Security Assessment Platform — Phase 1 foundation "
            "(auth, target management, dashboard) plus the preserved passive scan engine."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Middleware is added innermost-first: the last added is the outermost.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(
        PathRateLimitMiddleware,
        rules=[
            ("/api/scan", build_scan_limiter()),
            ("/api/assistant", build_assistant_limiter()),
            ("/api/auth", build_auth_limiter()),
            ("/api/targets", build_targets_limiter()),
        ],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(app)

    app.include_router(health.router, prefix=settings.api_prefix)
    app.include_router(auth.router, prefix=settings.api_prefix)
    app.include_router(scans.router, prefix=settings.api_prefix)
    app.include_router(assistant.router, prefix=settings.api_prefix)
    app.include_router(targets.router, prefix=settings.api_prefix)
    app.include_router(audit.router, prefix=settings.api_prefix)
    app.include_router(dashboard.router, prefix=settings.api_prefix)

    return app


app = create_app()
