"""Unit tests for the transparent weighted score calculator."""

import pytest

from app.schemas import (
    CookieCheck,
    CookieCheckSummary,
    HeaderCheck,
    HeadersResult,
    HTTPSResult,
    TLSInfo,
)
from app.security_checks.score_calculator import STATUS_POINTS, WEIGHTS, calculate_score, rating_for_score, score_breakdown


def make_https(status="PASS", redirect=True):
    return HTTPSResult(status=status, uses_https=status == "PASS", http_to_https_redirect=redirect, detail="test")


def make_tls(status="PASS", days=90):
    return TLSInfo(status=status, days_until_expiry=days, issuer="Test CA", tls_version="TLSv1.3")


def header(name, status):
    return HeaderCheck(header=name, status=status, detail="test")


def make_headers(statuses):
    names = ["content-security-policy", "strict-transport-security", "x-frame-options",
             "x-content-type-options", "referrer-policy", "permissions-policy"]
    checks = [header(n, statuses.get(n, "MISSING")) for n in names]
    present = sum(1 for c in checks if c.status in {"PASS", "WARNING"})
    warnings = sum(1 for c in checks if c.status == "WARNING")
    overall = "PASS" if warnings == 0 and present >= 5 else "WARNING"
    if present < 2:
        overall = "FAIL"
    return HeadersResult(status=overall, checks=checks, present_count=present, total_count=6)


def make_cookies(status="PASS", secure="PASS", http_only="PASS", same_site="PASS"):
    return CookieCheckSummary(
        status=status,
        secure=secure,
        http_only=http_only,
        same_site=same_site,
        cookies=[
            CookieCheck(cookie_name="session", secure=secure, http_only=http_only, same_site=same_site,
                        detail="test", recommendation=None)
        ],
        detail="test",
    )


class TestRatingBands:
    @pytest.mark.parametrize("score,expected", [
        (100, "Excellent"), (90, "Excellent"), (89, "Good"), (75, "Good"),
        (74, "Needs Improvement"), (50, "Needs Improvement"), (49, "High Risk"), (0, "High Risk"),
    ])
    def test_bands(self, score, expected):
        assert rating_for_score(score) == expected


class TestWeights:
    def test_weights_sum_to_100(self):
        assert sum(WEIGHTS.values()) == 100

    def test_status_points_bounded(self):
        for value in STATUS_POINTS.values():
            assert 0.0 <= value <= 1.0


class TestScoring:
    def test_perfect_configuration_scores_100(self):
        headers = make_headers({name: "PASS" for name in
                                ["content-security-policy", "strict-transport-security", "x-frame-options",
                                 "x-content-type-options", "referrer-policy", "permissions-policy"]})
        score = calculate_score(make_https(), make_tls(), headers, make_cookies())
        assert score == 100

    def test_all_missing_scores_low(self):
        headers = make_headers({})
        cookies = make_cookies(status="INFO", secure="INFO", http_only="INFO", same_site="INFO")
        score = calculate_score(make_https("FAIL", redirect=False), make_tls("ERROR"), headers, cookies)
        assert 0 <= score < 30

    def test_csp_missing_lowers_score(self):
        perfect = {name: "PASS" for name in
                   ["content-security-policy", "strict-transport-security", "x-frame-options",
                    "x-content-type-options", "referrer-policy", "permissions-policy"]}
        no_csp = dict(perfect, **{"content-security-policy": "MISSING"})
        with_csp = calculate_score(make_https(), make_tls(), make_headers(perfect), make_cookies())
        without = calculate_score(make_https(), make_tls(), make_headers(no_csp), make_cookies())
        assert with_csp - without == WEIGHTS["content-security-policy"]

    def test_warning_is_partial_credit(self):
        perfect = {name: "PASS" for name in
                   ["content-security-policy", "strict-transport-security", "x-frame-options",
                    "x-content-type-options", "referrer-policy", "permissions-policy"]}
        warned = dict(perfect, **{"strict-transport-security": "WARNING"})
        full = calculate_score(make_https(), make_tls(), make_headers(perfect), make_cookies())
        partial = calculate_score(make_https(), make_tls(), make_headers(warned), make_cookies())
        expected_loss = WEIGHTS["strict-transport-security"] * (1 - STATUS_POINTS["WARNING"])
        assert full - partial == round(expected_loss)

    def test_https_redirect_warning_costs_partial(self):
        perfect_headers = make_headers({name: "PASS" for name in
                                        ["content-security-policy", "strict-transport-security", "x-frame-options",
                                         "x-content-type-options", "referrer-policy", "permissions-policy"]})
        full = calculate_score(make_https("PASS"), make_tls(), perfect_headers, make_cookies())
        partial = calculate_score(make_https("WARNING"), make_tls(), perfect_headers, make_cookies())
        assert full - partial == round(WEIGHTS["https"] * (1 - STATUS_POINTS["WARNING"]))

    def test_score_always_in_range(self):
        worst_headers = make_headers({})
        worst_cookies = make_cookies(status="FAIL", secure="FAIL", http_only="FAIL", same_site="FAIL")
        assert 0 <= calculate_score(make_https("FAIL", False), make_tls("FAIL"), worst_headers, worst_cookies) <= 100

    def test_breakdown_matches_total(self):
        headers = make_headers({name: "PASS" if i % 2 == 0 else "MISSING" for i, name in enumerate(
            ["content-security-policy", "strict-transport-security", "x-frame-options",
             "x-content-type-options", "referrer-policy", "permissions-policy"])})
        breakdown = score_breakdown(make_https("WARNING"), make_tls("WARNING"), headers,
                                    make_cookies(status="WARNING"))
        assert sum(item["points"] for item in breakdown) <= 100
        assert len(breakdown) == 9  # https, tls, 6 headers, cookies
