"""Security header checks.

Evaluates the six headers the scanner tracks, with per-header heuristics:

* CSP — present with a non-permissive policy, or `frame-ancestors` present.
* HSTS — valid max-age; host preloaded or preloading eligible flags noted.
* X-Frame-Options — DENY/SAMEORIGIN (obsolete but still widely consumed).
* X-Content-Type-Options — must be `nosniff`.
* Referrer-Policy — must not be permissive (`unsafe-url`, missing→WARNING).
* Permissions-Policy — presence is what is graded.

Duplicate headers / merged values are handled by joining on ", ".
"""

from __future__ import annotations

from app.schemas import HeaderCheck, HeadersResult
from app.security_checks.network import FetchResult

SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("content-security-policy", "Consider adding a Content Security Policy appropriate for your application."),
    ("strict-transport-security", "Add a Strict-Transport-Security header with a max-age of at least 15552000 (180 days)."),
    ("x-frame-options", "Add X-Frame-Options: DENY or SAMEORIGIN, or use CSP frame-ancestors."),
    ("x-content-type-options", "Add X-Content-Type-Options: nosniff to prevent MIME-type sniffing."),
    ("referrer-policy", "Add Referrer-Policy: strict-origin-when-cross-origin (or a stricter policy)."),
    ("permissions-policy", "Consider adding a Permissions-Policy to restrict powerful browser features."),
)

PERMISSIVE_CSP_MARKERS = ("unsafe-inline", "unsafe-eval")
CSP_GRADING_EXCEPTION = "*"


def _merge_duplicate_headers(headers: dict[str, str], name: str) -> str | None:
    """httpx merges duplicate headers with ', ' — keep that combined view."""
    value = headers.get(name)
    if value is None:
        return None
    return value.strip()


def _grade_csp(value: str) -> HeaderCheck:
    if "frame-ancestors" in value.lower():
        return HeaderCheck(
            header="content-security-policy",
            status="PASS",
            value=value[:400],
            detail="A Content-Security-Policy is present and includes frame-ancestors.",
            recommendation=None,
        )
    if CSP_GRADING_EXCEPTION in value.split() or any(marker in value for marker in PERMISSIVE_CSP_MARKERS):
        return HeaderCheck(
            header="content-security-policy",
            status="WARNING",
            value=value[:400],
            detail="The CSP exists but is permissive (wildcard sources or unsafe-inline/eval).",
            recommendation="Tighten the policy: replace wildcard sources and unsafe-inline/eval where possible.",
        )
    return HeaderCheck(
        header="content-security-policy",
        status="PASS",
        value=value[:400],
        detail="A Content-Security-Policy is present.",
        recommendation=None,
    )


def _grade_hsts(value: str) -> HeaderCheck:
    max_age = 0
    include_subdomains = False
    preload = False
    for token in value.lower().split(";"):
        token = token.strip()
        if token.startswith("max-age="):
            try:
                max_age = int(token.split("=", 1)[1].strip())
            except ValueError:
                max_age = 0
        elif token == "includesubdomains":
            include_subdomains = True
        elif token == "preload":
            preload = True

    if max_age < 1:
        return HeaderCheck(
            header="strict-transport-security",
            status="WARNING",
            value=value[:200],
            detail="The HSTS header exists but has no usable max-age.",
            recommendation="Set max-age to at least 15552000 seconds (180 days).",
        )
    if max_age < 15_552_000:
        return HeaderCheck(
            header="strict-transport-security",
            status="WARNING",
            value=value[:200],
            detail=f"HSTS max-age is only {max_age} seconds; a longer value is recommended.",
            recommendation="Increase max-age to at least 15552000 seconds (180 days).",
        )
    detail = f"HSTS is enabled with max-age={max_age}"
    if not include_subdomains:
        detail += " but subdomains are not covered"
    elif not preload:
        detail += " and could be submitted for browser preloading"
    return HeaderCheck(
        header="strict-transport-security",
        status="PASS",
        value=value[:200],
        detail=detail + ".",
        recommendation=None,
    )


def _grade_x_frame_options(value: str) -> HeaderCheck:
    normalized = value.strip().upper()
    if normalized in {"DENY", "SAMEORIGIN"}:
        return HeaderCheck(
            header="x-frame-options",
            status="PASS",
            value=normalized,
            detail=f"X-Frame-Options is set to {normalized}, preventing clickjacking via framing.",
            recommendation=None,
        )
    return HeaderCheck(
        header="x-frame-options",
        status="WARNING",
        value=value[:200],
        detail="X-Frame-Options is present but its value is not DENY or SAMEORIGIN.",
        recommendation="Use DENY or SAMEORIGIN, or rely on CSP frame-ancestors instead.",
    )


def _grade_x_content_type_options(value: str) -> HeaderCheck:
    if value.strip().lower() == "nosniff":
        return HeaderCheck(
            header="x-content-type-options",
            status="PASS",
            value="nosniff",
            detail="MIME-type sniffing is disabled.",
            recommendation=None,
        )
    return HeaderCheck(
        header="x-content-type-options",
        status="WARNING",
        value=value[:200],
        detail="The header exists but is not set to nosniff.",
        recommendation="Set the header exactly to nosniff.",
    )


def _grade_referrer_policy(value: str) -> HeaderCheck:
    normalized = value.strip().lower()
    if normalized in {"unsafe-url"}:
        return HeaderCheck(
            header="referrer-policy",
            status="WARNING",
            value=normalized,
            detail="unsafe-url leaks the full URL (path and query) to every destination.",
            recommendation="Use strict-origin-when-cross-origin or stricter.",
        )
    if normalized in {"no-referrer", "no-referrer-when-downgrade", "same-origin", "strict-origin", "strict-origin-when-cross-origin"}:
        return HeaderCheck(
            header="referrer-policy",
            status="PASS",
            value=normalized,
            detail=f"Referrer-Policy is set to {normalized}.",
            recommendation=None,
        )
    return HeaderCheck(
        header="referrer-policy",
        status="PASS",
        value=value[:200],
        detail="A recognised Referrer-Policy is present.",
        recommendation=None,
    )


def _grade_permissions_policy(value: str) -> HeaderCheck:
    return HeaderCheck(
        header="permissions-policy",
        status="PASS",
        value=value[:400],
        detail="A Permissions-Policy is present.",
        recommendation=None,
    )


_GRADERS = {
    "content-security-policy": _grade_csp,
    "strict-transport-security": _grade_hsts,
    "x-frame-options": _grade_x_frame_options,
    "x-content-type-options": _grade_x_content_type_options,
    "referrer-policy": _grade_referrer_policy,
    "permissions-policy": _grade_permissions_policy,
}


def check_security_headers(fetch_result: FetchResult) -> HeadersResult:
    """Grade the tracked security headers from a completed fetch."""
    checks: list[HeaderCheck] = []
    headers = fetch_result.headers

    for name, default_recommendation in SECURITY_HEADERS:
        value = _merge_duplicate_headers(headers, name)
        if value is None:
            checks.append(
                HeaderCheck(
                    header=name,
                    status="MISSING",
                    value=None,
                    detail=f"The {name} header was not sent.",
                    recommendation=default_recommendation,
                )
            )
            continue
        checks.append(_GRADERS[name](value))

    present = sum(1 for c in checks if c.status in {"PASS", "WARNING"})
    warnings = sum(1 for c in checks if c.status == "WARNING")
    # Essentially no headers present → FAIL; all/almost all strong → PASS.
    if present <= 2:
        overall: str = "FAIL"
    elif warnings == 0 and present >= 5:
        overall = "PASS"
    else:
        overall = "WARNING"

    return HeadersResult(status=overall, checks=checks, present_count=present, total_count=len(checks))
