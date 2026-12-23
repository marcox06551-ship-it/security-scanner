"""Unit tests for the security headers checker."""

import pytest

from app.schemas import Status
from app.security_checks.headers_checker import check_security_headers
from app.security_checks.network import FetchResult


def make_fetch(headers: dict[str, str] | None = None) -> FetchResult:
    return FetchResult(url="https://example.com/", status_code=200, headers=headers or {}, final_url="https://example.com/")


class TestMissingHeaders:
    def test_all_missing(self):
        result = check_security_headers(make_fetch())
        assert result.status == "FAIL"
        assert len(result.checks) == 6
        assert all(c.status == "MISSING" for c in result.checks)
        assert all(c.recommendation for c in result.checks)

    def test_only_csp_present_is_fail(self):
        result = check_security_headers(make_fetch({"content-security-policy": "default-src 'self'"}))
        assert result.status == "FAIL"
        assert result.present_count == 1


class TestHeaderGrading:
    def test_strong_csp_passes(self):
        result = check_security_headers(make_fetch({"content-security-policy": "default-src 'self'; object-src 'none'"}))
        csp = next(c for c in result.checks if c.header == "content-security-policy")
        assert csp.status == "PASS"

    def test_permissive_csp_warns(self):
        result = check_security_headers(make_fetch({"content-security-policy": "default-src *; script-src 'unsafe-inline'"}))
        csp = next(c for c in result.checks if c.header == "content-security-policy")
        assert csp.status == "WARNING"

    def test_csp_frame_ancestors_passes(self):
        result = check_security_headers(make_fetch({"content-security-policy": "frame-ancestors 'self'"}))
        csp = next(c for c in result.checks if c.header == "content-security-policy")
        assert csp.status == "PASS"

    def test_hsts_long_max_age_passes(self):
        result = check_security_headers(make_fetch({"strict-transport-security": "max-age=31536000; includeSubDomains"}))
        hsts = next(c for c in result.checks if c.header == "strict-transport-security")
        assert hsts.status == "PASS"

    def test_hsts_short_max_age_warns(self):
        result = check_security_headers(make_fetch({"strict-transport-security": "max-age=300"}))
        hsts = next(c for c in result.checks if c.header == "strict-transport-security")
        assert hsts.status == "WARNING"

    def test_hsts_without_max_age_warns(self):
        result = check_security_headers(make_fetch({"strict-transport-security": "includeSubDomains"}))
        hsts = next(c for c in result.checks if c.header == "strict-transport-security")
        assert hsts.status == "WARNING"

    @pytest.mark.parametrize("value", ["DENY", "SAMEORIGIN"])
    def test_xfo_valid_values_pass(self, value):
        result = check_security_headers(make_fetch({"x-frame-options": value}))
        xfo = next(c for c in result.checks if c.header == "x-frame-options")
        assert xfo.status == "PASS"

    def test_xfo_invalid_value_warns(self):
        result = check_security_headers(make_fetch({"x-frame-options": "ALLOW-FROM https://example.com"}))
        xfo = next(c for c in result.checks if c.header == "x-frame-options")
        assert xfo.status == "WARNING"

    def test_nosniff_passes(self):
        result = check_security_headers(make_fetch({"x-content-type-options": "nosniff"}))
        xcto = next(c for c in result.checks if c.header == "x-content-type-options")
        assert xcto.status == "PASS"

    def test_wrong_nosniff_value_warns(self):
        result = check_security_headers(make_fetch({"x-content-type-options": "nosniff, something"}))
        xcto = next(c for c in result.checks if c.header == "x-content-type-options")
        assert xcto.status == "WARNING"

    @pytest.mark.parametrize("value", ["strict-origin-when-cross-origin", "no-referrer", "same-origin", "strict-origin"])
    def test_referrer_policy_passes(self, value):
        result = check_security_headers(make_fetch({"referrer-policy": value}))
        rp = next(c for c in result.checks if c.header == "referrer-policy")
        assert rp.status == "PASS"

    def test_unsafe_url_referrer_warns(self):
        result = check_security_headers(make_fetch({"referrer-policy": "unsafe-url"}))
        rp = next(c for c in result.checks if c.header == "referrer-policy")
        assert rp.status == "WARNING"

    def test_permissions_policy_present_passes(self):
        result = check_security_headers(make_fetch({"permissions-policy": "camera=(), geolocation=(self)"}))
        pp = next(c for c in result.checks if c.header == "permissions-policy")
        assert pp.status == "PASS"


class TestOverallStatus:
    def test_all_strong_headers_pass(self):
        strong = {
            "content-security-policy": "default-src 'self'",
            "strict-transport-security": "max-age=31536000; includeSubDomains",
            "x-frame-options": "DENY",
            "x-content-type-options": "nosniff",
            "referrer-policy": "strict-origin-when-cross-origin",
            "permissions-policy": "camera=()",
        }
        result = check_security_headers(make_fetch(strong))
        assert result.status == "PASS"
        assert result.present_count == 6

    def test_majority_missing_is_fail(self):
        weak = {
            "x-content-type-options": "nosniff",
            "referrer-policy": "no-referrer",
        }
        result = check_security_headers(make_fetch(weak))
        assert result.status == "FAIL"
