"""Celery application (Redis broker/result backend).

Phase 1 wires the worker infrastructure only. Scans are still executed
synchronously by the existing API. Phase 2 will move long-running scans onto
this worker (`app.workers.tasks`), keeping the scanner engine independent of
the API layer.

Run a worker from `backend/`:
    celery -A app.workers.celery_app:celery_app worker --loglevel=INFO
"""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "securescan",
    broker=settings.effective_celery_broker_url,
    backend=settings.effective_celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    broker_connection_retry_on_startup=True,
)
