"""Rate limiter stores: in-process memory and Redis-backed.

Both implement the same `allow(key, now=...)` interface so the middleware does
not care which store is active.

* `SlidingWindowRateLimiter` — single-process, thread-safe. Good for local dev.
* `RedisSlidingWindowLimiter` — shared store for multi-worker / container
  deployments (Redis is already part of the stack for Celery). Falls back to
  the in-memory limiter when Redis is unreachable so a Redis outage does not
  disable rate limiting entirely.
"""

import threading
import uuid
from dataclasses import dataclass, field

from app.core.logging import get_logger
from app.core.security import epoch_seconds

logger = get_logger(__name__)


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


class RedisSlidingWindowLimiter:
    """Sliding-window limiter backed by a Redis sorted set.

    A small check-then-add race exists under high concurrency (two requests
    may both pass at the exact limit). This is acceptable for abuse
    throttling; use a Lua script if strict atomicity is ever required.
    """

    def __init__(
        self,
        max_hits: int,
        window_seconds: int,
        redis_url: str,
        namespace: str = "securescan:rl",
    ) -> None:
        if max_hits < 1 or window_seconds < 1:
            raise ValueError("max_hits and window_seconds must be positive")
        self._max_hits = max_hits
        self._window_seconds = window_seconds
        self._namespace = namespace
        self._fallback = SlidingWindowRateLimiter(max_hits, window_seconds)
        try:
            import redis

            self._client = redis.Redis.from_url(
                redis_url,
                socket_timeout=1.0,
                socket_connect_timeout=1.0,
                decode_responses=True,
            )
        except Exception:  # pragma: no cover - depends on environment
            logger.warning("Redis unavailable for rate limiting; using in-memory fallback")
            self._client = None

    @property
    def max_hits(self) -> int:
        return self._max_hits

    @property
    def window_seconds(self) -> int:
        return self._window_seconds

    def allow(self, key: str, *, now: int | None = None) -> bool:
        current = now if now is not None else epoch_seconds()
        if self._client is None:
            return self._fallback.allow(key, now=current)
        redis_key = f"{self._namespace}:{key}"
        try:
            pipe = self._client.pipeline()
            pipe.zremrangebyscore(redis_key, 0, current - self._window_seconds)
            pipe.zcard(redis_key)
            _, count = pipe.execute()
            if int(count) >= self._max_hits:
                return False
            pipe = self._client.pipeline()
            pipe.zadd(redis_key, {f"{current}:{uuid.uuid4().hex}": current})
            pipe.expire(redis_key, self._window_seconds + 1)
            pipe.execute()
            return True
        except Exception as exc:  # noqa: BLE001 - Redis outage must not break requests
            logger.warning("Redis rate limiter failed (%s); using in-memory fallback", exc.__class__.__name__)
            return self._fallback.allow(key, now=current)

    def reset(self) -> None:
        """Clear in-memory fallback state (used by tests)."""
        self._fallback.reset()
