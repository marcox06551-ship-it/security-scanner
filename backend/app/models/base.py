"""Shared model helpers."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current UTC time (naive, stored as UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
