"""SecureScan FastAPI application entrypoint.

Run locally:  uvicorn app.main:app --reload --port 8000  (from backend/)
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import assistant, auth, health, scans
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit_middleware import (
    PathRateLimitMiddleware,
    SecurityHeadersMiddleware,
    build_assistant_limiter,
    build_auth_limiter,
    build_scan_limiter,
)
from app.database import create_tables

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Startup/shutdown: verify the database schema is present."""
    settings = get_settings()
    if settings.environment != "testing":
        create_tables()
        logger.info("Startup complete (env=%s, db=%s)", settings.environment, settings.database_url.split("://")[0])
    yield
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Defensive website security checker — safe, passive configuration checks only.",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # CORS must wrap the rate limiter so preflights are not counted.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(
        PathRateLimitMiddleware,
        rules=[
            ("/api/scan", build_scan_limiter()),
            ("/api/assistant", build_assistant_limiter()),
            ("/api/auth", build_auth_limiter()),
        ],
    )
    app.add_middleware(SecurityHeadersMiddleware)

    app.include_router(health.router, prefix=settings.api_prefix)
    app.include_router(auth.router, prefix=settings.api_prefix)
    app.include_router(scans.router, prefix=settings.api_prefix)
    app.include_router(assistant.router, prefix=settings.api_prefix)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        """Log and sanitise any unhandled error (never leak internals)."""
        logger.exception("Unhandled error on %s %s", _request.method, _request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error. The issue has been logged."},
        )

    return app


app = create_app()
