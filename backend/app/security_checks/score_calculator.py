"""Security score calculator.

Fully transparent, weighted rules. Every check contributes a fixed number of
points; each status earns a fixed share of that allocation. No hidden state,
no thresholds magic — the entire model is the two tables below plus the rating
bands in `rating_for_score`.

Weights (total 100):

  HTTPS availability + HTTP→HTTPS redirect   20
  TLS certificate health                     15
  Content-Security-Policy                    12
  Strict-Transport-Security                  10
  X-Frame-Options                             7
  X-Content-Type-Options                      7
  Referrer-Policy                             7
  Permissions-Policy                          7
  Cookie security (aggregate)                15
--------------------------------------------
  Total                                     100
"""

from __future__ import annotations

from app.schemas import (
    CookieCheckSummary,
    HTTPSResult,
    HeadersResult,
    Status,
    TLSInfo,
)

STATUS_POINTS: dict[Status, float] = {
    "PASS": 1.0,
    "INFO": 0.85,
    "MISSING": 0.0,
    "WARNING": 0.4,
    "FAIL": 0.0,
    "ERROR": 0.15,
}

WEIGHTS: dict[str, int] = {
    "https": 20,
    "tls": 15,
    "content-security-policy": 12,
    "strict-transport-security": 10,
    "x-frame-options": 7,
    "x-content-type-options": 7,
    "referrer-policy": 7,
    "permissions-policy": 7,
    "cookies": 15,
}

_HEADER_WEIGHT_KEY = {
    "content-security-policy": "content-security-policy",
    "strict-transport-security": "strict-transport-security",
    "x-frame-options": "x-frame-options",
    "x-content-type-options": "x-content-type-options",
    "referrer-policy": "referrer-policy",
    "permissions-policy": "permissions-policy",
}


def rating_for_score(score: int) -> str:
    """Map a 0-100 score to one of the four rating bands."""
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 50:
        return "Needs Improvement"
    return "High Risk"


def _header_status(headers: HeadersResult, name: str) -> Status:
    for check in headers.checks:
        if check.header == name:
            return check.status
    return "MISSING"


def calculate_score(
    https: HTTPSResult,
    tls: TLSInfo,
    headers: HeadersResult,
    cookies: CookieCheckSummary,
) -> int:
    """Compute the 0-100 security score from check results."""
    https_points = STATUS_POINTS[https.status] * WEIGHTS["https"]
    tls_points = STATUS_POINTS[tls.status] * WEIGHTS["tls"]

    header_points = 0.0
    for check in headers.checks:
        weight = WEIGHTS[_HEADER_WEIGHT_KEY[check.header]]
        header_points += STATUS_POINTS[check.status] * weight

    # Aggregate cookie status drives the whole cookie allocation.
    cookie_points = STATUS_POINTS[cookies.status] * WEIGHTS["cookies"]

    total = https_points + tls_points + header_points + cookie_points
    score = round(total)
    return max(0, min(100, score))


def score_breakdown(
    https: HTTPSResult,
    tls: TLSInfo,
    headers: HeadersResult,
    cookies: CookieCheckSummary,
) -> list[dict[str, object]]:
    """Return a human-readable breakdown (useful for the dashboard and tests)."""
    breakdown: list[dict[str, object]] = []

    https_points = round(STATUS_POINTS[https.status] * WEIGHTS["https"])
    breakdown.append(
        {"check": "HTTPS", "status": https.status, "weight": WEIGHTS["https"], "points": https_points}
    )

    tls_points = round(STATUS_POINTS[tls.status] * WEIGHTS["tls"])
    breakdown.append(
        {"check": "TLS certificate", "status": tls.status, "weight": WEIGHTS["tls"], "points": tls_points}
    )

    for check in headers.checks:
        weight = WEIGHTS[_HEADER_WEIGHT_KEY[check.header]]
        points = round(STATUS_POINTS[check.status] * weight)
        breakdown.append(
            {"check": check.header, "status": check.status, "weight": weight, "points": points}
        )

    cookie_points = round(STATUS_POINTS[cookies.status] * WEIGHTS["cookies"])
    breakdown.append(
        {"check": "Cookies", "status": cookies.status, "weight": WEIGHTS["cookies"], "points": cookie_points}
    )
    return breakdown
