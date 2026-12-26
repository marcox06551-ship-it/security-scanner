"""FastAPI middleware and helpers for rate limiting.

A single middleware dispatches by path prefix to per-route-group limiters,
which keeps the middleware stack small and predictable.
"""

from collections.abc import Awaitable, Callable

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.rate_limiter import RedisSlidingWindowLimiter, SlidingWindowRateLimiter
from app.core.security import epoch_seconds

logger = get_logger(__name__)

Limiter = SlidingWindowRateLimiter | RedisSlidingWindowLimiter


def client_ip(request: Request) -> str:
    """Best-effort client identifier for rate limiting.

    Only honours `X-Forwarded-For` when the deployment is explicitly
    configured to sit behind a trusted reverse proxy (otherwise a client
    could spoof it and bypass limits).
    """
    settings = get_settings()
    if settings.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class PathRateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiter applied per client and per route group."""

    def __init__(self, app: Callable, rules: list[tuple[str, Limiter]]) -> None:
        super().__init__(app)
        # Most specific prefixes first.
        self._rules = sorted(rules, key=lambda item: len(item[0]), reverse=True)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path
        for prefix, limiter in self._rules:
            if not path.startswith(prefix):
                continue
            key = f"{prefix}:{client_ip(request)}"
            if not limiter.allow(key, now=epoch_seconds()):
                logger.info("Rate limit exceeded for %s on %s", key, path)
                # Return the response directly: an HTTPException raised inside
                # BaseHTTPMiddleware bypasses FastAPI's exception handlers.
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "detail": "Too many requests. Please slow down and try again shortly.",
                        "code": "rate_limited",
                        "request_id": getattr(request.state, "request_id", "-"),
                    },
                    headers={"Retry-After": str(limiter.window_seconds)},
                )
            break
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add baseline defensive headers to every API response."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Cache-Control", "no-store")
        return response


def _build_limiter(max_hits: int, window_seconds: int) -> Limiter:
    settings = get_settings()
    if settings.rate_limit_backend == "redis":
        return RedisSlidingWindowLimiter(max_hits, window_seconds, settings.redis_url)
    return SlidingWindowRateLimiter(max_hits, window_seconds)


def build_scan_limiter() -> Limiter:
    settings = get_settings()
    return _build_limiter(settings.rate_limit_scan_requests, settings.rate_limit_scan_window_seconds)


def build_auth_limiter() -> Limiter:
    settings = get_settings()
    return _build_limiter(settings.rate_limit_auth_requests, settings.rate_limit_auth_window_seconds)


def build_assistant_limiter() -> Limiter:
    settings = get_settings()
    return _build_limiter(settings.rate_limit_assistant_requests, settings.rate_limit_assistant_window_seconds)


def build_targets_limiter() -> Limiter:
    settings = get_settings()
    return _build_limiter(settings.rate_limit_targets_requests, settings.rate_limit_targets_window_seconds)
