"""Tests for reusable egress validation (DNS checks, redirect validation, revalidation)."""

import pytest

from app.core.scan_guard import (
    resolve_and_validate_destination,
    revalidate_before_connect,
    validate_redirect_destination,
)
from app.core.url_validator import URLValidationError, revalidate_destination, validate_redirect, validate_target_url


@pytest.fixture()
def public_dns(monkeypatch):
    def fake_resolve(hostname: str) -> list[str]:
        mapping = {
            "example.com": ["93.184.216.34"],
            "cdn.example.com": ["93.184.216.35"],
            "rebind.example.com": ["10.0.0.7"],
            "missing.invalid": None,
        }
        if hostname not in mapping or mapping[hostname] is None:
            raise URLValidationError(f"The hostname '{hostname}' could not be resolved.")
        return mapping[hostname]

    monkeypatch.setattr("app.core.url_validator.resolve_hostname_addresses", fake_resolve)
    return fake_resolve


class TestResolveAndValidate:
    def test_public_destination_returns_validated_addresses(self, public_dns):
        check = resolve_and_validate_destination("https://example.com/path")
        assert check.url.hostname == "example.com"
        assert check.addresses == ("93.184.216.34",)

    def test_dns_resolving_to_private_address_is_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            resolve_and_validate_destination("https://rebind.example.com")

    def test_unresolvable_hostname_is_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            resolve_and_validate_destination("https://missing.invalid")

    def test_literal_private_ip_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            revalidate_destination("http://169.254.169.254/latest/meta-data")

    def test_revalidate_before_connect_uses_same_rules(self, public_dns):
        assert revalidate_before_connect("https://cdn.example.com").addresses == ("93.184.216.35",)


class TestRedirectValidation:
    def test_relative_redirect_to_public_host_allowed(self, public_dns):
        check = validate_redirect_destination("https://example.com/start", "/next")
        assert str(check.url.normalized).startswith("https://example.com")

    def test_redirect_to_private_ip_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect_destination("https://example.com", "http://127.0.0.1/admin")

    def test_redirect_to_private_hostname_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect_destination("https://example.com", "https://rebind.example.com/")

    def test_redirect_to_metadata_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect_destination("https://example.com", "http://169.254.169.254/latest/meta-data")

    def test_redirect_to_unsupported_scheme_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect_destination("https://example.com", "file:///etc/passwd")

    def test_redirect_with_credentials_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect_destination("https://example.com", "https://user:pass@cdn.example.com/")

    def test_missing_location_rejected(self, public_dns):
        with pytest.raises(URLValidationError):
            validate_redirect("https://example.com", None)
        with pytest.raises(URLValidationError):
            validate_redirect("https://example.com", "   ")

    def test_strict_target_validation_accepts_public(self, public_dns):
        assert validate_target_url("example.com").normalized == "https://example.com/"
