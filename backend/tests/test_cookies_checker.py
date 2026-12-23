"""Unit tests for the cookie attributes checker."""

from app.security_checks.cookies_checker import check_cookies
from app.security_checks.network import FetchResult


def make_fetch(set_cookies: list[str] | None = None) -> FetchResult:
    return FetchResult(
        url="https://example.com/",
        status_code=200,
        final_url="https://example.com/",
        set_cookie_headers=set_cookies or [],
    )


class TestNoCookies:
    def test_no_cookies_is_info(self):
        result = check_cookies(make_fetch())
        assert result.status == "INFO"
        assert result.cookies == []


class TestCookieAttributes:
    def test_fully_secured_cookie_passes(self):
        result = check_cookies(make_fetch(["session=abc123; Path=/; Secure; HttpOnly; SameSite=Lax"]))
        assert result.status == "PASS"
        assert result.secure == "PASS"
        assert result.http_only == "PASS"
        assert result.same_site == "PASS"

    def test_missing_secure_warns(self):
        result = check_cookies(make_fetch(["session=abc123; Path=/; HttpOnly; SameSite=Lax"]))
        assert result.secure == "WARNING"
        assert result.status == "WARNING"

    def test_missing_samesite_warns(self):
        result = check_cookies(setup := make_fetch(["session=abc123; Path=/; Secure; HttpOnly"]))
        assert result.same_site == "WARNING"

    def test_samesite_none_warns(self):
        result = check_cookies(make_fetch(["session=abc123; Secure; SameSite=None"]))
        assert result.same_site == "WARNING"

    def test_samesite_strict_passes(self):
        result = check_cookies(make_fetch(["session=abc123; Secure; SameSite=Strict"]))
        assert result.same_site == "PASS"

    def test_non_session_cookie_without_httponly_is_acceptable(self):
        # A purely client-side preference cookie without HttpOnly is common
        # and should not fail the aggregate HttpOnly summary.
        result = check_cookies(make_fetch(["theme=dark; Path=/; Secure; SameSite=Lax"]))
        assert result.http_only in {"INFO", "PASS"}

    def test_multiple_cookies_aggregated(self):
        result = check_cookies(make_fetch([
            "session=abc123; Secure; HttpOnly; SameSite=Lax",
            "prefs=dark; Secure; SameSite=Lax",
        ]))
        assert len(result.cookies) == 2
        # prefs is not session-like, so missing HttpOnly is INFO, not a warning.
        assert result.status == "PASS"
        assert result.http_only == "PASS"

    def test_garbage_cookie_does_not_crash(self):
        result = check_cookies(make_fetch([":::not-a-cookie:::"]))
        assert result.status in {"INFO", "WARNING", "PASS"}
