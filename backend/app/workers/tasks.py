"""Celery tasks.

Phase 1 exposes only a non-destructive health probe. Scanning tasks will be
added in Phase 2 and must reuse `app.scanner` + `app.core.scan_guard` so all
outbound requests go through the strict SSRF guard.
"""

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(name="securescan.healthcheck")
def worker_healthcheck() -> dict[str, str]:
    """Simple task to verify the worker can consume jobs from Redis."""
    logger.info("Worker healthcheck task executed", extra={"action": "worker.healthcheck"})
    return {"status": "ok", "worker": "securescan"}
