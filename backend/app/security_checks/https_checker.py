"""HTTPS availability and HTTP→HTTPS redirect check.

PASS  — the site is reachable over HTTPS and plain HTTP redirects to it.
WARNING — HTTPS works but plaintext HTTP does not redirect to HTTPS.
FAIL  — the site could not be reached over HTTPS at all.
"""

from app.core.logging import get_logger
from app.schemas import HTTPSResult, Status, TLSInfo
from app.security_checks.network import FetchResult, fetch
from app.security_checks.ssl_checker import inspect_certificate

logger = get_logger(__name__)


def check_https(hostname: str, port: int | None) -> tuple[HTTPSResult, TLSInfo, FetchResult | None]:
    """Run the HTTPS check; also returns TLS info and the fetched response.

    The TLS inspection is performed by `ssl_checker` using a dedicated socket
    so certificate metadata is available even when the HTTP fetch fails.
    """
    normalized = f"https://{hostname}" + (f":{port}" if port else "") + "/"

    https_fetch: FetchResult | None = None
    https_ok = False
    if port == 80:
        # Explicit http:// port requested — still probe HTTPS on 443 for info.
        https_probe = fetch(f"https://{hostname}/", read_body=False)
        https_ok = https_probe.ok
    else:
        https_fetch = fetch(normalized, read_body=False)
        https_ok = https_fetch.ok

    if not https_ok:
        return (
            HTTPSResult(
                status="FAIL",
                uses_https=False,
                detail="The website could not be reached over HTTPS. It may be offline, "
                "behind a firewall, or not serving TLS on port 443.",
            ),
            TLSInfo(status="ERROR", error="No TLS session could be established."),
            None,
        )

    # Probe the plaintext endpoint once to see whether it redirects to HTTPS.
    # This is a single, polite GET to http://<host>/ — a configuration check,
    # not an attack — and is explicitly allowed by the engine for this purpose.
    # follow_redirects=False (not max_redirects=0) so the 3xx itself is returned
    # instead of raising TooManyRedirects.
    http_probe = fetch(f"http://{hostname}/", read_body=False, allow_http=True, allow_redirects=False)
    redirected = (
        http_probe.ok
        and http_probe.status_code in (301, 302, 303, 307, 308)
        and (http_probe.headers.get("location", "").startswith("https://") or _redirect_chain_reaches_https(http_probe))
    )

    if redirected:
        detail = "HTTPS is enabled and plaintext HTTP traffic is redirected to HTTPS."
        status: Status = "PASS"
    else:
        detail = (
            "HTTPS works, but plaintext HTTP does not redirect to HTTPS. "
            "Visitors who type the bare domain may reach an unencrypted version."
        )
        status = "WARNING"

    cert = inspect_certificate(hostname, port if port not in (None, 443) else None)
    return HTTPSResult(status=status, uses_https=True, http_to_https_redirect=redirected, detail=detail), cert, https_fetch


def _redirect_chain_reaches_https(probe: FetchResult) -> bool:
    """Some servers redirect http→relative or scheme-relative paths."""
    if probe.final_url.startswith("https://"):
        return True
    return any((hop.location or "").startswith("https://") for hop in probe.redirects)
