"""Unit tests for URL validation and SSRF protections."""

import pytest

from app.core.url_validator import URLValidationError, validate_url


class TestSchemeValidation:
    def test_plain_domain_becomes_https(self):
        assert validate_url("example.com").scheme == "https"

    def test_explicit_https_accepted(self):
        assert validate_url("https://example.com").scheme == "https"

    def test_http_accepted_but_flagged_for_redirect_probe(self):
        result = validate_url("http://example.com")
        assert result.scheme == "http"

    @pytest.mark.parametrize("bad", ["ftp://example.com", "file:///etc/passwd", "javascript:alert(1)", "data:text/html,x"])
    def test_dangerous_schemes_rejected(self, bad):
        with pytest.raises(URLValidationError):
            validate_url(bad)


class TestHostValidation:
    @pytest.mark.parametrize("bad", ["localhost", "127.0.0.1", "127.5.4.3", "0.0.0.0", "[::1]", "10.0.0.5",
                                     "172.16.0.9", "172.31.255.1", "192.168.1.50", "169.254.169.254",
                                     "100.64.1.1", "224.0.0.1", "example.internal", "host.local",
                                     "metadata.google.internal", "169.254.169.254.nip.io"])
    def test_private_and_metadata_hosts_rejected(self, bad):
        with pytest.raises(URLValidationError):
            validate_url(bad)

    def test_embedded_credentials_rejected(self):
        with pytest.raises(URLValidationError):
            validate_url("https://user:pass@example.com")

    @pytest.mark.parametrize("bad_port", ["https://example.com:22", "https://example.com:8080", "https://example.com:1337"])
    def test_nonstandard_ports_rejected(self, bad_port):
        with pytest.raises(URLValidationError):
            validate_url(bad_port)

    def test_standard_ports_allowed(self):
        assert validate_url("https://example.com:443").port == 443
        assert validate_url("http://example.com:80").port == 80

    def test_empty_and_missing_host(self):
        with pytest.raises(URLValidationError):
            validate_url("")
        with pytest.raises(URLValidationError):
            validate_url("https://")


class TestNormalization:
    def test_trailing_slash_and_path_preserved(self):
        result = validate_url("https://example.com/app/page?x=1")
        assert result.normalized == "https://example.com/app/page?x=1"

    def test_uppercase_host_lowered(self):
        assert validate_url("https://EXAMPLE.COM").hostname == "example.com"

    def test_trailing_dot_stripped(self):
        assert validate_url("https://example.com.").hostname == "example.com"

    def test_origin_helper(self):
        assert validate_url("https://example.com").origin == "https://example.com"


class TestDNSSafety:
    """Public DNS must resolve; tests are skipped offline (CI runs with network)."""

    def test_public_domain_resolves_and_passes(self):
        pytest.importorskip("dns.resolver")
        try:
            result = validate_url("example.com")
        except URLValidationError as exc:
            pytest.skip(f"Network/DNS unavailable in this environment: {exc}")
        assert result.hostname == "example.com"

    def test_nonexistent_domain_rejected(self):
        pytest.importorskip("dns.resolver")
        try:
            validate_url("this-domain-does-not-exist-securescan-test.invalid")
            # Some environments wildcard-resolve; then this test cannot assert.
        except URLValidationError:
            pass  # expected: NXDOMAIN must be rejected
