"""URL validation and SSRF protection.

The scanner accepts user-supplied URLs, so every URL must be normalised and
validated against a strict allow-policy before any network request is made:

* only http/https schemes
* a hostname that is not an IP-literal in private/reserved space
* hostnames that resolve (all A/AAAA records) to public unicast addresses only
* explicit blocklist for localhost variants, metadata services and cloud
  instance-metadata endpoints (e.g. 169.254.169.254)
* optional custom DNS resolver for deployments that can bind a local resolver
"""

from dataclasses import dataclass
from ipaddress import ip_address, ip_network
from socket import gaierror, herror
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import dns.resolver
import dns.exception

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_URL_LENGTH = 2_048
MAX_HOSTNAME_LENGTH = 253
ALLOWED_PORTS = {None, 80, 443}

# Networks that must never be scanned (loopback, private, link-local, etc.).
_BLOCKED_NETWORKS = [
    ip_network(cidr)
    for cidr in (
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
        "169.254.0.0/16", "172.16.0.0/12", "192.0.0.0/24", "192.0.2.0/24",
        "192.168.0.0/16", "198.18.0.0/15", "198.51.100.0/24", "203.0.113.0/24",
        "224.0.0.0/4", "240.0.0.0/4", "::1/128", "::/128", "fc00::/7",
        "fe80::/10", "ff00::/8",
    )
]

# Literal hostnames that must never be scanned even if DNS is unavailable.
_BLOCKED_HOSTS = {"localhost"}

# Blocked domains (metadata services, testing endpoints and this app itself).
_BLOCKED_DOMAIN_SUFFIXES = (
    ".local", ".internal", ".lan", ".home", ".corp", ".intranet", ".localdomain",
    ".metadata.google.internal",
)
_BLOCKED_DOMAINS = {
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
    "securescan.local",
    "backend",
    "frontend",
    "api",
    "db",
}


class URLValidationError(ValueError):
    """Raised when a user-supplied URL fails validation."""


@dataclass(frozen=True)
class ValidatedURL:
    """A normalised, validated target URL."""

    original: str
    normalized: str
    scheme: str
    hostname: str
    port: int | None
    path: str

    @property
    def origin(self) -> str:
        """Scheme + hostname (+ explicit port if non-default)."""
        if self.port is None:
            return f"{self.scheme}://{self.hostname}"
        return f"{self.scheme}://{self.hostname}:{self.port}"


def _is_blocked_ip(address_str: str) -> bool:
    """Return True if the IP is private, loopback, link-local or otherwise reserved."""
    try:
        addr = ip_address(address_str)
    except ValueError:
        return True
    if addr.is_multicast or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_private or addr.is_unspecified:
        return True
    return any(addr in network for network in _BLOCKED_NETWORKS)


def _validate_literal_ip(host: str) -> None:
    """Reject URLs whose hostname is an IP literal in blocked space."""
    try:
        addr = ip_address(host)
    except ValueError:
        return
    if _is_blocked_ip(str(addr)):
        raise URLValidationError(f"Blocked IP address: {host}")
    if addr.version == 6 and addr.ipv4_mapped:
        if _is_blocked_ip(str(addr.ipv4_mapped)):
            raise URLValidationError(f"Blocked IPv4-mapped address: {host}")


def _validate_dns(hostname: str, resolver_nameservers: list[str] | None) -> None:
    """Resolve the hostname and require every answer to be public unicast."""
    resolver = dns.resolver.Resolver(configure=False)
    if resolver_nameservers:
        resolver.nameservers = resolver_nameservers
    else:
        try:
            resolver = dns.resolver.Resolver(configure=True)
        except Exception:  # pragma: no cover - rare misconfigured environments
            logger.warning("Could not configure OS DNS resolver; falling back to defaults")
    resolver.lifetime = 5.0
    resolver.timeout = 5.0

    for record_type in ("A", "AAAA"):
        try:
            answers = resolver.resolve(hostname, record_type)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
            continue
        except OSError:
            continue
        for rdata in answers:
            if _is_blocked_ip(str(rdata)):
                raise URLValidationError(f"Hostname '{hostname}' resolves to a private or reserved address.")


def validate_url(raw_url: str) -> ValidatedURL:
    """Validate a user-supplied URL for safe, non-intrusive scanning.

    Raises `URLValidationError` with a user-safe message when the URL is not
    acceptable.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise URLValidationError("Please enter a website URL.")
    if len(raw_url) > MAX_URL_LENGTH:
        raise URLValidationError("URL is too long.")

    candidate = raw_url.strip()
    if not candidate:
        raise URLValidationError("Please enter a website URL.")

    if "://" not in candidate:
        candidate = f"https://{candidate}"

    try:
        parts = urlsplit(candidate)
    except ValueError as exc:
        raise URLValidationError("The URL could not be parsed.") from exc

    scheme = (parts.scheme or "").lower()
    if scheme not in {"http", "https"}:
        raise URLValidationError("Only http:// and https:// URLs are supported.")

    hostname = (parts.hostname or "").strip().rstrip(".")
    if not hostname:
        raise URLValidationError("The URL is missing a hostname.")
    if len(hostname) > MAX_HOSTNAME_LENGTH:
        raise URLValidationError("The hostname is too long.")

    # Credentials embedded in the URL are a smell and never needed for a scan.
    if parts.username or parts.password:
        raise URLValidationError("URLs with embedded credentials are not supported.")

    try:
        port = parts.port  # None when default; ValueError when invalid/out of range
    except ValueError as exc:
        raise URLValidationError("The URL port is invalid.") from exc
    if port is not None and port not in ALLOWED_PORTS:
        raise URLValidationError("Only standard web ports (80, 443) are allowed.")

    path = parts.path or "/"
    query = f"?{parts.query}" if parts.query else ""

    lowered = hostname.lower()
    if lowered in _BLOCKED_HOSTS or lowered.split(".")[0] in _BLOCKED_HOSTS and "." not in lowered:
        raise URLValidationError("Localhost and internal hostnames cannot be scanned.")
    if lowered.endswith(_BLOCKED_DOMAIN_SUFFIXES) or lowered in _BLOCKED_DOMAINS:
        raise URLValidationError("Internal or metadata hostnames cannot be scanned.")

    _validate_literal_ip(lowered)
    _validate_dns(lowered, get_settings().scan_dns_resolver and [get_settings().scan_dns_resolver])

    normalized = urlunsplit((scheme, lowered + (f":{port}" if port else ""), path, parts.query, ""))
    return ValidatedURL(
        original=raw_url.strip(),
        normalized=normalized,
        scheme=scheme,
        hostname=lowered,
        port=port,
        path=path + query,
    )


def safe_fetch_url(raw_url: str, **kwargs: Any) -> ValidatedURL:
    """Validate then return the target; kept separate from network I/O."""
    return validate_url(raw_url)


__all__ = [
    "ValidatedURL",
    "URLValidationError",
    "safe_fetch_url",
    "validate_url",
]
