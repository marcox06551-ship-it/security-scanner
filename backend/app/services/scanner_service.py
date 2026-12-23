"""Scan orchestration service.

Runs every security check against a validated target and assembles the final
`ScanResponse`. All network access goes through `security_checks.network`,
which enforces timeouts, redirect limits and HTTPS-only policy.
"""

import time
from datetime import datetime, timezone

from app.core.logging import get_logger
from app.core.url_validator import validate_url
from app.schemas import ScanResponse
from app.security_checks.cookies_checker import check_cookies
from app.security_checks.headers_checker import check_security_headers
from app.security_checks.https_checker import check_https
from app.security_checks.redirect_checker import (
    analyze_redirects,
    find_mixed_content,
    quick_http_analysis,
)
from app.security_checks.recommendations import build_recommendations
from app.security_checks.score_calculator import calculate_score, rating_for_score

logger = get_logger(__name__)


class ScanError(Exception):
    """Raised when a scan cannot be completed for a syntactically valid target."""


def run_scan(raw_url: str) -> ScanResponse:
    """Validate the URL, run all checks and build the report.

    Raises `ScanError` when the target is unreachable so the API layer can
    return a clean 502 instead of a partial report.
    """
    started = time.monotonic()
    target = validate_url(raw_url)
    logger.info("Scan started for %s", target.hostname)

    https_result, tls_result, main_fetch = check_https(target.hostname, target.port)
    if main_fetch is None or not main_fetch.ok:
        error = (main_fetch.error if main_fetch else None) or tls_result.error or "Target unreachable over HTTPS."
        raise ScanError(error)

    headers_result = check_security_headers(main_fetch)
    cookies_result = check_cookies(main_fetch)
    redirect_result = analyze_redirects(main_fetch)
    http_analysis = quick_http_analysis(main_fetch)
    mixed_content = find_mixed_content(main_fetch)

    score = calculate_score(https_result, tls_result, headers_result, cookies_result)
    recommendations = build_recommendations(
        https_result, tls_result, headers_result, cookies_result, redirect_result, mixed_content
    )
    duration_ms = int((time.monotonic() - started) * 1000)

    response = ScanResponse(
        url=target.original,
        normalized_url=target.normalized,
        hostname=target.hostname,
        security_score=score,
        rating=rating_for_score(score),
        https=https_result,
        ssl_tls=tls_result,
        headers=headers_result,
        cookies=cookies_result,
        redirects=redirect_result,
        http_analysis=http_analysis,
        recommendations=recommendations,
        scan_time=datetime.now(timezone.utc).isoformat(),
        scan_duration_ms=duration_ms,
    )
    logger.info("Scan finished for %s: score=%s rating=%s (%sms)", target.hostname, score, response.rating, duration_ms)
    return response
