"""URL validation and SSRF protection.

The scanner accepts user-supplied URLs, so every URL must be normalised and
validated against a strict allow-policy before any network request is made:

* only http/https schemes
* strict hostname syntax (public DNS name or IP literal)
* no embedded credentials and only standard web ports
* literal and DNS-resolved IPs must be public unicast addresses (blocks
  loopback, RFC1918, link-local, CGNAT, multicast, reserved ranges, IPv4-mapped
  IPv6 and cloud instance-metadata endpoints)
* explicit blocklist for localhost variants, internal suffixes and metadata
  services
* optional custom DNS resolver for deployments that can bind a local resolver

The module also exposes reusable helpers for future scanning connections:
`resolve_hostname_addresses`, `is_blocked_address`, `revalidate_destination`
and `validate_redirect`.
"""

import re
from dataclasses import dataclass
from ipaddress import ip_address, ip_network
from typing import Any
from urllib.parse import urljoin, urlsplit, urlunsplit

import dns.exception
import dns.resolver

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
    ".localhost", ".metadata.google.internal",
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
    "redis",
    "localhost",
}

_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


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


def is_blocked_address(address_str: str) -> bool:
    """Return True if the IP is private, loopback, link-local or otherwise reserved.

    Unparseable values return True (fail closed).
    """
    try:
        addr = ip_address(address_str)
    except ValueError:
        return True
    if (
        addr.is_multicast
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_private
        or addr.is_unspecified
    ):
        return True
    if addr.version == 6 and addr.ipv4_mapped is not None:
        if is_blocked_address(str(addr.ipv4_mapped)):
            return True
    return any(addr in network for network in _BLOCKED_NETWORKS)


# Backwards-compatible private alias (used by existing tests/code).
def _is_blocked_ip(address_str: str) -> bool:
    return is_blocked_address(address_str)


def _validate_literal_ip(host: str) -> None:
    """Reject URLs whose hostname is an IP literal in blocked space."""
    try:
        addr = ip_address(host)
    except ValueError:
        return
    if is_blocked_address(str(addr)):
        raise URLValidationError(f"Blocked IP address: {host}")
    if addr.version == 6 and addr.ipv4_mapped is not None:
        if is_blocked_address(str(addr.ipv4_mapped)):
            raise URLValidationError(f"Blocked IPv4-mapped address: {host}")


def _validate_hostname_syntax(hostname: str) -> None:
    """Reject invalid hostnames, single labels and obfuscated numeric IPs."""
    try:
        ip_address(hostname)
        return  # IP literals are validated separately
    except ValueError:
        pass

    if ":" in hostname or "[" in hostname or "]" in hostname:
        raise URLValidationError("The hostname is invalid.")
    if len(hostname) > MAX_HOSTNAME_LENGTH:
        raise URLValidationError("The hostname is too long.")
    if not hostname.isascii():
        raise URLValidationError("The hostname must use ASCII characters.")
    if hostname.startswith(".") or hostname.endswith(".") or ".." in hostname:
        raise URLValidationError("The hostname is invalid.")

    labels = hostname.split(".")
    if len(labels) < 2:
        raise URLValidationError("The hostname is not a valid public domain name.")
    if any(not label for label in labels):
        raise URLValidationError("The hostname is invalid.")
    if all(label.isdigit() for label in labels):
        # Decimal / octal / shorthand IP notation (e.g. 2130706433 or 127.1).
        raise URLValidationError("Obfuscated IP addresses are not allowed.")
    for label in labels:
        if not _LABEL_RE.match(label):
            raise URLValidationError("The hostname contains invalid characters.")
    tld = labels[-1]
    if len(tld) < 2 or not (tld.isalpha() or tld.startswith("xn--")):
        raise URLValidationError("The hostname is not a valid public domain name.")


def resolve_hostname_addresses(hostname: str) -> list[str]:
    """Resolve a hostname to its A/AAAA addresses.

    Uses the optional configured resolver, otherwise the OS resolver. Raises
    `URLValidationError` when the hostname cannot be resolved.
    """
    settings = get_settings()
    resolver = dns.resolver.Resolver(configure=False)
    if settings.scan_dns_resolver:
        resolver.nameservers = [settings.scan_dns_resolver]
    else:
        try:
            resolver = dns.resolver.Resolver(configure=True)
        except Exception:  # pragma: no cover - rare misconfigured environments
            logger.warning("Could not configure OS DNS resolver; falling back to defaults")
    resolver.lifetime = 5.0
    resolver.timeout = 5.0

    addresses: list[str] = []
    resolved_any = False
    for record_type in ("A", "AAAA"):
        try:
            answers = resolver.resolve(hostname, record_type)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            continue
        except (dns.resolver.NoNameservers, dns.exception.Timeout, OSError):
            continue
        resolved_any = True
        for rdata in answers:
            addresses.append(str(rdata))

    if not resolved_any or not addresses:
        raise URLValidationError(f"The hostname '{hostname}' could not be resolved.")
    return addresses


def validate_resolved_addresses(hostname: str, addresses: list[str]) -> None:
    """Require every resolved address to be public unicast."""
    if not addresses:
        raise URLValidationError(f"The hostname '{hostname}' could not be resolved.")
    for address in addresses:
        if is_blocked_address(address):
            raise URLValidationError(
                f"Hostname '{hostname}' resolves to a private or reserved address."
            )


def _validate_dns(hostname: str, strict: bool = False) -> None:
    """Resolve the hostname and require every answer to be public unicast.

    In non-strict mode (used by the legacy scanner validator) a DNS lookup
    failure is tolerated and private literal targets are still rejected by
    policy. In strict mode (target registration) unresolvable hostnames are
    rejected.
    """
    try:
        addresses = resolve_hostname_addresses(hostname)
    except URLValidationError:
        if strict:
            raise
        return
    validate_resolved_addresses(hostname, addresses)


def _validate(raw_url: str, *, strict_dns: bool) -> ValidatedURL:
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

    if parts.username is not None or parts.password is not None:
        raise URLValidationError("URLs with embedded credentials are not supported.")

    hostname = (parts.hostname or "").strip().rstrip(".").lower()
    if not hostname:
        raise URLValidationError("The URL is missing a hostname.")
    if len(hostname) > MAX_HOSTNAME_LENGTH:
        raise URLValidationError("The hostname is too long.")

    try:
        port = parts.port  # None when default; ValueError when invalid/out of range
    except ValueError as exc:
        raise URLValidationError("The URL port is invalid.") from exc
    if port is not None and port not in ALLOWED_PORTS:
        raise URLValidationError("Only standard web ports (80, 443) are allowed.")

    path = parts.path or "/"
    query = f"?{parts.query}" if parts.query else ""

    if hostname in _BLOCKED_HOSTS or hostname in _BLOCKED_DOMAINS:
        raise URLValidationError("Localhost and internal hostnames cannot be scanned.")
    if hostname.endswith(_BLOCKED_DOMAIN_SUFFIXES):
        raise URLValidationError("Internal or metadata hostnames cannot be scanned.")

    _validate_hostname_syntax(hostname)
    _validate_literal_ip(hostname)
    # Reject wildcard-DNS tricks like 169.254.169.254.nip.io where a blocked IP
    # literal appears as a dot-separated prefix of the hostname.
    labels = hostname.split(".")
    for index in range(1, len(labels)):
        candidate_prefix = ".".join(labels[:index])
        try:
            if is_blocked_address(candidate_prefix):
                raise URLValidationError(
                    "Hostnames embedding private or metadata addresses are not allowed."
                )
        except ValueError:
            continue
    _validate_dns(hostname, strict=True)

    normalized = urlunsplit(
        (scheme, hostname + (f":{port}" if port else ""), path, parts.query, "")
    )
    return ValidatedURL(
        original=raw_url.strip(),
        normalized=normalized,
        scheme=scheme,
        hostname=hostname,
        port=port,
        path=path + query,
    )


def validate_url(raw_url: str) -> ValidatedURL:
    """Validate a user-supplied URL for safe, non-intrusive scanning.

    Fail-closed: the hostname must resolve and every resolved address must be
    public. Literal and DNS-resolved private targets are always rejected.
    """
    return _validate(raw_url, strict_dns=True)


def validate_target_url(raw_url: str) -> ValidatedURL:
    """Strict validation for registering a target (no network connections).

    Rejects unresolvable hostnames in addition to every SSRF rule. This
    function only performs DNS lookups — it does not fetch the target.
    """
    return _validate(raw_url, strict_dns=True)


def revalidate_destination(raw_url: str) -> ValidatedURL:
    """Re-validate a destination immediately before a future network connection.

    Intended to defeat DNS rebinding (TOCTOU): call again right before connect
    and connect only to the validated addresses.
    """
    return _validate(raw_url, strict_dns=True)


def validate_redirect(
    current_url: str, location: str | None
) -> ValidatedURL:
    """Resolve and re-validate a redirect Location against the same policy.

    Rejects missing locations, scheme downgrades/changes (non-http(s)),
    embedded credentials, private/metadata destinations and invalid hosts.
    """
    if not location or not isinstance(location, str) or not location.strip():
        raise URLValidationError("Redirect response is missing a Location header.")
    base = validate_url(current_url)
    try:
        target = urljoin(base.normalized, location.strip())
    except ValueError as exc:
        raise URLValidationError("The redirect location could not be parsed.") from exc
    return validate_target_url(target)


def safe_fetch_url(raw_url: str, **kwargs: Any) -> ValidatedURL:
    """Validate then return the target; kept separate from network I/O."""
    return validate_url(raw_url)


__all__ = [
    "ValidatedURL",
    "URLValidationError",
    "is_blocked_address",
    "resolve_hostname_addresses",
    "revalidate_destination",
    "safe_fetch_url",
    "validate_redirect",
    "validate_resolved_addresses",
    "validate_target_url",
    "validate_url",
]
