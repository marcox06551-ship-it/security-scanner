"""Recommendations builder.

Turns the structured scan findings into a prioritized, de-duplicated list of
defensive recommendations (high → medium → low).
"""

from app.schemas import (
    HTTPSResult,
    HeadersResult,
    CookieCheckSummary,
    Recommendation,
    RedirectResult,
    TLSInfo,
)

_HIGH = "high"
_MEDIUM = "medium"
_LOW = "low"


def _https_recs(https: HTTPSResult) -> list[Recommendation]:
    recs: list[Recommendation] = []
    if https.status == "FAIL":
        recs.append(
            Recommendation(
                priority=_HIGH,
                title="Serve the website over HTTPS",
                description="The site could not be reached over HTTPS. Obtain a TLS certificate "
                "(e.g. via Let's Encrypt) and enable HTTPS on your web server or CDN.",
                check="HTTPS",
            )
        )
    elif https.status == "WARNING":
        recs.append(
            Recommendation(
                priority=_MEDIUM,
                title="Redirect all plaintext HTTP traffic to HTTPS",
                description="http:// requests are not being redirected to https://. Add a permanent "
                "(301) redirect at the server or CDN level so no traffic is served unencrypted.",
                check="HTTPS",
            )
        )
    return recs


def _tls_recs(tls: TLSInfo) -> list[Recommendation]:
    recs: list[Recommendation] = []
    if tls.status == "FAIL":
        recs.append(
            Recommendation(
                priority=_HIGH,
                title="Fix the TLS certificate problem",
                description=tls.error or "The TLS certificate is invalid or could not be verified.",
                check="TLS",
            )
        )
    elif tls.status == "WARNING" and tls.days_until_expiry is not None:
        recs.append(
            Recommendation(
                priority=_MEDIUM,
                title="Renew the TLS certificate soon",
                description=f"The certificate expires in {tls.days_until_expiry} day(s). Renew before expiry to avoid downtime.",
                check="TLS",
            )
        )
    return recs


def _header_recs(headers: HeadersResult) -> list[Recommendation]:
    recs: list[Recommendation] = []
    for check in headers.checks:
        if check.status in {"MISSING", "WARNING"} and check.recommendation:
            recs.append(
                Recommendation(
                    priority=_MEDIUM if check.status == "WARNING" else _HIGH if check.header == "content-security-policy" else _MEDIUM,
                    title=f"Add or fix the {check.header} header",
                    description=check.recommendation,
                    check="Security Headers",
                )
            )
    return recs


def _cookie_recs(cookies: CookieCheckSummary) -> list[Recommendation]:
    recs: list[Recommendation] = []
    seen: set[str] = set()
    for cookie in cookies.cookies:
        finding = cookie.recommendation
        if finding and finding not in seen:
            seen.add(finding)
            recs.append(
                Recommendation(
                    priority=_MEDIUM,
                    title=f"Review cookie attributes ({cookie.cookie_name})",
                    description=finding,
                    check="Cookies",
                )
            )
    return recs


def _redirect_recs(redirects: RedirectResult) -> list[Recommendation]:
    recs: list[Recommendation] = []
    if redirects.hop_count >= 3:
        recs.append(
            Recommendation(
                priority=_LOW,
                title="Reduce redirect chain length",
                description=f"The request passes through {redirects.hop_count} redirect(s). "
                "Shorter chains improve load time and reduce the window for interception.",
                check="Redirects",
            )
        )
    return recs


def build_recommendations(
    https: HTTPSResult,
    tls: TLSInfo,
    headers: HeadersResult,
    cookies: CookieCheckSummary,
    redirects: RedirectResult,
    mixed_content: list[str],
) -> list[Recommendation]:
    """Combine per-check findings into one prioritized list."""
    recs: list[Recommendation] = []
    recs += _https_recs(https)
    recs += _tls_recs(tls)
    recs += _header_recs(headers)
    recs += _cookie_recs(cookies)
    recs += _redirect_recs(redirects)

    if mixed_content:
        samples = ", ".join(mixed_content[:3])
        recs.append(
            Recommendation(
                priority=_MEDIUM,
                title="Remove mixed content references",
                description=f"Assets referenced over plain http:// were found ({samples}). "
                "Load all subresources over HTTPS so the page stays fully encrypted.",
                check="Mixed Content",
            )
        )

    order = {_HIGH: 0, _MEDIUM: 1, _LOW: 2}
    recs.sort(key=lambda r: order[r.priority])
    return recs
