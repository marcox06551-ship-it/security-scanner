"""Redirect chain analysis and mixed-content quick check.

Uses the single HTTPS fetch performed by the engine — no extra requests —
so redirect analysis stays passive. Also scans the body preview for
`http://` subresource references (mixed content signals).
"""

from __future__ import annotations

import re

from app.schemas import HTTPAnalysis, RedirectResult, Status
from app.security_checks.network import FetchResult

_MAX_HOPS_REPORTED = 6

_MIXED_CONTENT_PATTERN = re.compile(
    r"""(?:src|href)\s*=\s*(?:"|')(http://[^"'\s>]{4,200})(?:"|')""",
    re.IGNORECASE,
)


def analyze_redirects(fetch_result: FetchResult) -> RedirectResult:
    """Summarise the redirect chain observed during the HTTPS fetch."""
    hops = fetch_result.redirects
    redirected = len(hops) > 1 or (bool(hops) and hops[0].url != fetch_result.final_url)

    if fetch_result.error:
        status: Status = "ERROR"
        detail = f"The redirect check could not run: {fetch_result.error}"
    elif redirected:
        status = "INFO"
        detail = f"{len(hops) - 1} redirect(s) before the final response."
    else:
        status = "INFO"
        detail = "No redirects: the first request returned the final response."

    return RedirectResult(
        status=status,
        redirected=redirected,
        final_url=fetch_result.final_url or fetch_result.url,
        hop_count=max(0, len(hops) - 1),
        hops=hops[:_MAX_HOPS_REPORTED],
        detail=detail,
    )


def quick_http_analysis(fetch_result: FetchResult) -> HTTPAnalysis:
    """Derive basic HTTP facts (status, timing, headers, body preview)."""
    body_preview: str | None = None
    if fetch_result.body:
        preview = fetch_result.body[:400].strip()
        body_preview = preview or None

    return HTTPAnalysis(
        final_status_code=fetch_result.status_code,
        response_time_ms=fetch_result.elapsed_ms,
        server=fetch_result.headers.get("server"),
        content_type=fetch_result.headers.get("content-type"),
        content_length_bytes=(
            int(fetch_result.headers["content-length"]) if fetch_result.headers.get("content-length", "").isdigit() else None
        ),
        response_headers=fetch_result.headers,
        body_preview=body_preview,
    )


def find_mixed_content(fetch_result: FetchResult) -> list[str]:
    """Return up to five http:// subresource references found in the body."""
    if not fetch_result.body:
        return []
    return _MIXED_CONTENT_PATTERN.findall(fetch_result.body[:20000])[:5]
