"""Cookie security check.

Parses `Set-Cookie` headers returned by the target for the `Secure`,
`HttpOnly` and `SameSite` attributes. This is an *observable-attributes*
check: browsers hide `HttpOnly` from JavaScript, and a server-side scan
cannot see which flags a browser session actually received unless the
server sets them on this response — so missing flags are reported as
WARNING (needs review) rather than FAIL.
"""

from __future__ import annotations

import re

from app.core.logging import get_logger
from app.schemas import CookieCheck, CookieCheckSummary, Status
from app.security_checks.network import FetchResult

logger = get_logger(__name__)

_SESSION_COOKIE_HINTS = ("session", "sess", "sid", "auth", "token", "login", "id")

_VALID_COOKIE_NAME = re.compile(r"^[^\s;,=\"']+$")


def _parse_cookie_header(header: str) -> tuple[str, dict[str, str], bool]:
    """Return (name, attributes, parse_ok) for one Set-Cookie header.

    Attributes are lower-cased; value-less flags (Secure, HttpOnly) map to
    an empty string. Parsed manually because `http.cookies.SimpleCookie`
    mishandles several real-world attribute combinations across versions.
    """
    parts = header.split(";")
    if not parts:
        return "", {}, False
    name_value = parts[0].strip()
    if "=" not in name_value:
        return "", {}, False
    name = name_value.split("=", 1)[0].strip().strip('"')
    if not name or not _VALID_COOKIE_NAME.match(name):
        return "", {}, False

    attrs: dict[str, str] = {}
    for raw_attribute in parts[1:]:
        attribute = raw_attribute.strip()
        if not attribute:
            continue
        key, sep, value = attribute.partition("=")
        attrs[key.strip().lower()] = value.strip() if sep else ""
    return name, attrs, True


def _attribute_status(value: str | None, flag_expected: bool) -> Status:
    if not flag_expected:
        return "INFO"
    return "PASS" if value is not None else "WARNING"


def check_cookies(fetch_result: FetchResult) -> CookieCheckSummary:
    """Evaluate cookie security attributes from a completed fetch."""
    raw_headers = fetch_result.set_cookie_headers
    if not raw_headers:
        return CookieCheckSummary(
            status="INFO",
            secure="INFO",
            http_only="INFO",
            same_site="INFO",
            cookies=[],
            detail="No cookies were observed in the response. Nothing to evaluate.",
        )

    checks: list[CookieCheck] = []
    for header in raw_headers:
        name, attrs, ok = _parse_cookie_header(header)
        if not name:
            logger.info("Could not parse Set-Cookie header: %.120s", header)
            continue

        secure_value: str | None = attrs.get("secure")
        httponly_value: str | None = attrs.get("httponly")
        samesite_value: str | None = attrs.get("samesite") or None

        looks_like_session = any(hint in name.lower() for hint in _SESSION_COOKIE_HINTS)
        secure_status: Status = _attribute_status(secure_value, flag_expected=True)
        httponly_status: Status = _attribute_status(httponly_value, flag_expected=looks_like_session or bool(secure_value))
        samesite_status: Status
        if samesite_value:
            samesite_status = "PASS" if samesite_value.lower() in {"strict", "lax"} else "WARNING"
        else:
            samesite_status = "WARNING"

        details: list[str] = []
        recommendations: list[str] = []
        if secure_status == "WARNING":
            details.append("missing the Secure flag")
            recommendations.append("Set the Secure attribute so the cookie is only sent over HTTPS.")
        if httponly_status == "WARNING" and looks_like_session:
            details.append("session-like cookie without HttpOnly")
            recommendations.append("Set HttpOnly on session cookies so JavaScript cannot read them.")
        if samesite_status == "WARNING":
            details.append("no SameSite attribute")
            recommendations.append("Set SameSite=Lax (or Strict) to limit cross-site request exposure.")

        detail = (
            f"Cookie '{name}' is " + ", ".join(details) + "."
            if details
            else f"Cookie '{name}' has Secure, HttpOnly and SameSite set appropriately."
        )
        recommendation = " ".join(recommendations) if recommendations else None

        checks.append(
            CookieCheck(
                cookie_name=name,
                secure=secure_status,
                http_only=httponly_status,
                same_site=samesite_status,
                same_site_value=samesite_value,
                detail=detail,
                recommendation=recommendation,
            )
        )

    if not checks:
        return CookieCheckSummary(
            status="INFO",
            secure="INFO",
            http_only="INFO",
            same_site="INFO",
            cookies=[],
            detail="Cookies were sent but none could be parsed for attribute review.",
        )

    any_warning = any(
        c.secure == "WARNING" or c.http_only == "WARNING" or c.same_site == "WARNING" for c in checks
    )
    all_good = all(
        (c.secure in {"PASS", "INFO"}) and (c.http_only in {"PASS", "INFO", "WARNING"}) and c.same_site == "PASS"
        for c in checks
    )
    summary_status: Status = "PASS" if all_good and not any_warning else "WARNING"

    aggregate_secure: Status = "PASS" if all(c.secure == "PASS" for c in checks) else "WARNING"
    aggregate_httponly = "PASS" if all(c.http_only in {"PASS", "INFO"} for c in checks) else "WARNING"
    aggregate_samesite: Status = "PASS" if all(c.same_site == "PASS" for c in checks) else "WARNING"

    return CookieCheckSummary(
        status=summary_status,
        secure=aggregate_secure,
        http_only=aggregate_httponly,
        same_site=aggregate_samesite,
        cookies=checks,
        detail=f"{len(checks)} cookie(s) observed; review the attribute summary above.",
    )
