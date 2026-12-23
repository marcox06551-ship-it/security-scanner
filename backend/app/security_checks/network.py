"""Safe HTTP networking for the scan engine.

Design rules:

* HTTPS-only at the engine level (plain HTTP is used once, deliberately, by the
  HTTPS checker to verify the http→https redirect, and that call opts in).
* Timeouts on every request (connect + read).
* Redirect count bounded.
* Response bodies truncated to a small cap; bodies are never required.
* Politeness delay between engine requests to keep the scan low-impact.
* Detailed exceptions are collapsed into `FetchResult.error` so one unreachable
  endpoint never aborts a whole scan.
"""

import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas import RedirectHop

logger = get_logger(__name__)


@dataclass
class FetchResult:
    """Outcome of a single engine HTTP request (never raises for HTTP errors)."""

    url: str
    status_code: int | None = None
    headers: dict[str, str] = field(default_factory=dict)
    set_cookie_headers: list[str] = field(default_factory=list)
    body: str | None = None
    final_url: str = ""
    elapsed_ms: int | None = None
    redirects: list[RedirectHop] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.status_code is not None and self.error is None


@contextmanager
def _https_only_fetch(enabled: bool = True) -> Iterator[None]:
    """Defense-in-depth: refuse any non-HTTPS request made through httpx.

    The scan engine never intentionally talks plaintext HTTP except the
    redirect probe in `https_checker`, which disables this guard by passing
    `allow_http=True` to `fetch`.
    """
    if not enabled:
        yield
        return
    patched = False
    original = None
    try:
        original = httpx.Client._send_single_request  # type: ignore[attr-defined]

        def _guard(client: httpx.Client, request: httpx.Request) -> httpx.Response:
            if request.url.scheme != "https":
                raise httpx.HTTPError(f"Engine blocked non-HTTPS request to {request.url.host}")
            return original(client, request)  # type: ignore[misc]

        httpx.Client._send_single_request = _guard  # type: ignore[method-assign]
        patched = True
    except Exception:  # pragma: no cover - only if httpx internals change
        logger.warning("Could not enforce HTTPS-only patch on httpx; relying on request-time checks")
    try:
        yield
    finally:
        if patched and original is not None:
            httpx.Client._send_single_request = original  # type: ignore[method-assign]


def _build_timeout() -> httpx.Timeout:
    settings = get_settings()
    return httpx.Timeout(
        connect=settings.scan_connect_timeout_seconds,
        read=settings.scan_request_timeout_seconds,
        write=settings.scan_connect_timeout_seconds,
        pool=settings.scan_connect_timeout_seconds,
    )


def _friendly_error(exc: Exception) -> str:
    if isinstance(exc, httpx.ConnectError):
        return "Could not connect to the target (connection refused or network unreachable)."
    if isinstance(exc, httpx.ConnectTimeout):
        return "Connection to the target timed out."
    if isinstance(exc, httpx.ReadTimeout):
        return "The target took too long to respond."
    if isinstance(exc, httpx.TooManyRedirects):
        return "The target exceeded the allowed number of redirects."
    if isinstance(exc, httpx.InvalidURL):
        return "The target URL is invalid."
    if isinstance(exc, httpx.HTTPError):
        return f"HTTP request failed: {exc.__class__.__name__}"
    return f"Unexpected request failure: {exc.__class__.__name__}"


def fetch(
    url: str,
    *,
    method: str = "GET",
    allow_redirects: bool = True,
    read_body: bool = True,
    allow_http: bool = False,
    max_redirects: int | None = None,
) -> FetchResult:
    """Perform one safe, bounded HTTP(S) request and never raise for HTTP errors.

    `allow_http=True` is reserved for the redirect probe; everything else is
    HTTPS-only regardless of the URL scheme.
    """
    settings = get_settings()
    started = time.monotonic()
    result = FetchResult(url=url)

    if url.lower().startswith("http://") and not allow_http:
        result.error = "Engine policy: plaintext HTTP requests are not permitted for this check."
        return result

    try:
        with _https_only_fetch(not allow_http), httpx.Client(
            follow_redirects=allow_redirects,
            max_redirects=max_redirects if max_redirects is not None else settings.scan_max_redirects,
            timeout=_build_timeout(),
            headers={
                "User-Agent": settings.scan_user_agent,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
            },
            verify=True,
        ) as client:
            response = client.request(method, url)
            result.status_code = response.status_code
            result.headers = {k.lower(): v for k, v in response.headers.items()}
            result.set_cookie_headers = response.headers.get_list("set-cookie")
            result.final_url = str(response.url)
            for hop in response.history:
                result.redirects.append(
                    RedirectHop(url=str(hop.url), status_code=hop.status_code, location=hop.headers.get("location"))
                )
            result.redirects.append(RedirectHop(url=str(response.url), status_code=response.status_code, location=None))
            if read_body:
                raw = response.content[: settings.scan_max_response_bytes]
                charset = response.charset_encoding or "utf-8"
                result.body = raw.decode(charset, errors="replace")
    except Exception as exc:  # noqa: BLE001 - collapsed into FetchResult.error
        result.error = _friendly_error(exc)
        logger.info("Fetch failed for %s: %s", url, result.error)
    finally:
        result.elapsed_ms = int((time.monotonic() - started) * 1000)

    time.sleep(settings.scan_politeness_delay_seconds)
    return result
