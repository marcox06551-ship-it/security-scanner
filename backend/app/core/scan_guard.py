"""Reusable egress guard for future scanning connections.

Phase 1 does not add any new network fetching. This module prepares the
building blocks that Phase 2 scanning workers must use before every connection
and on every redirect hop:

* `resolve_and_validate_destination(url)` — strict URL validation plus DNS
  resolution, returning the only addresses a client may connect to.
* `validate_redirect_destination(current_url, location)` — resolve and
  re-validate a redirect target (SSRF-safe redirect validation).
* `revalidate_before_connect(url)` — call immediately before connecting to
  defend against DNS rebinding between validation and connection time.
"""

from dataclasses import dataclass
from ipaddress import ip_address

from app.core import url_validator
from app.core.url_validator import (
    URLValidationError,
    ValidatedURL,
    is_blocked_address,
    revalidate_destination,
    validate_redirect,
    validate_resolved_addresses,
)


@dataclass(frozen=True)
class DestinationCheck:
    """A validated destination and the public addresses it may connect to."""

    url: ValidatedURL
    addresses: tuple[str, ...]


def _addresses_for(url: ValidatedURL) -> tuple[str, ...]:
    try:
        ip_address(url.hostname)
        addresses = [url.hostname]
    except ValueError:
        # Resolve through the module so tests/deployments can swap the resolver.
        addresses = url_validator.resolve_hostname_addresses(url.hostname)
    validate_resolved_addresses(url.hostname, addresses)
    return tuple(addresses)


def resolve_and_validate_destination(raw_url: str) -> DestinationCheck:
    """Strictly validate a URL and resolve it to public addresses only."""
    validated = revalidate_destination(raw_url)
    return DestinationCheck(url=validated, addresses=_addresses_for(validated))


def validate_redirect_destination(current_url: str, location: str | None) -> DestinationCheck:
    """Resolve a redirect hop and re-validate the destination against SSRF rules."""
    validated = validate_redirect(current_url, location)
    return DestinationCheck(url=validated, addresses=_addresses_for(validated))


def revalidate_before_connect(raw_url: str) -> DestinationCheck:
    """Re-check URL + DNS immediately before a connection attempt."""
    return resolve_and_validate_destination(raw_url)


__all__ = [
    "DestinationCheck",
    "URLValidationError",
    "is_blocked_address",
    "resolve_and_validate_destination",
    "revalidate_before_connect",
    "validate_redirect_destination",
]
