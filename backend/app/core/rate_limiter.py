"""In-process sliding-window rate limiter.

Suitable for a single-process deployment. For multi-worker / multi-container
deployments swap the underlying store for Redis (the call sites only depend on
`rate_limiter.allow`).
"""

import threading
from dataclasses import dataclass, field

from app.core.security import epoch_seconds


@dataclass
class _Window:
    hits: list[int] = field(default_factory=list)


class SlidingWindowRateLimiter:
    """Sliding-window limiter keyed by (bucket, client key)."""

    def __init__(self, max_hits: int, window_seconds: int) -> None:
        if max_hits < 1 or window_seconds < 1:
            raise ValueError("max_hits and window_seconds must be positive")
        self._max_hits = max_hits
        self._window_seconds = window_seconds
        self._lock = threading.Lock()
        self._buckets: dict[str, _Window] = {}
        self._last_gc = 0

    @property
    def max_hits(self) -> int:
        return self._max_hits

    @property
    def window_seconds(self) -> int:
        return self._window_seconds

    def allow(self, key: str, *, now: int | None = None) -> bool:
        """Return True if the action is allowed for `key`, recording the hit."""
        current = now if now is not None else epoch_seconds()
        with self._lock:
            self._gc(current)
            window = self._buckets.setdefault(key, _Window())
            window.hits[:] = [h for h in window.hits if h > current - self._window_seconds]
            if len(window.hits) >= self._max_hits:
                return False
            window.hits.append(current)
            return True

    def reset(self) -> None:
        """Clear all state (used by tests)."""
        with self._lock:
            self._buckets.clear()

    def _gc(self, current: int) -> None:
        """Drop expired buckets every ~10 windows to bound memory usage."""
        if current - self._last_gc < self._window_seconds * 10:
            return
        self._last_gc = current
        stale = [k for k, w in self._buckets.items() if not w.hits or w.hits[-1] <= current - self._window_seconds]
        for key in stale:
            del self._buckets[key]
