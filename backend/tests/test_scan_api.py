"""API tests for health, scan endpoint auth/validation, and scan history."""

from unittest import mock

import pytest


@pytest.fixture()
def fake_scan_response():
    """A minimal but valid ScanResponse for mocking the engine."""
    from app.schemas import (
        CookieCheckSummary,
        HeadersResult,
        HTTPSResult,
        HTTPAnalysis,
        Recommendation,
        RedirectHop,
        RedirectResult,
        ScanResponse,
        TLSInfo,
    )

    return ScanResponse(
        url="https://example.com",
        normalized_url="https://example.com/",
        hostname="example.com",
        security_score=78,
        rating="Good",
        https=HTTPSResult(status="PASS", uses_https=True, http_to_https_redirect=True, detail="ok"),
        ssl_tls=TLSInfo(status="PASS", issuer="Test CA", days_until_expiry=90, tls_version="TLSv1.3"),
        headers=HeadersResult(status="WARNING", checks=[], present_count=3, total_count=6),
        cookies=CookieCheckSummary(status="PASS", secure="PASS", http_only="PASS", same_site="PASS",
                                   cookies=[], detail="ok"),
        redirects=RedirectResult(status="INFO", redirected=False, final_url="https://example.com/",
                                 hop_count=0, hops=[RedirectHop(url="https://example.com/", status_code=200)],
                                 detail="ok"),
        http_analysis=HTTPAnalysis(final_status_code=200, response_time_ms=120, server="testserver",
                                   response_headers={"server": "testserver"}),
        recommendations=[Recommendation(priority="medium", title="Add CSP", description="…", check="Security Headers")],
        scan_time="2026-01-01T00:00:00+00:00",
        scan_duration_ms=150,
    )


class TestHealth:
    def test_health_ok(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["database"].startswith("sqlite")


class TestScanEndpoint:
    def test_scan_requires_auth(self, client):
        response = client.post("/api/scan", json={"url": "https://example.com"})
        assert response.status_code == 401

    def test_scan_rejects_private_target(self, client, auth_headers):
        response = client.post("/api/scan", json={"url": "http://192.168.1.1"}, headers=auth_headers)
        assert response.status_code == 422
        assert "private" in response.json()["detail"].lower() or "blocked" in response.json()["detail"].lower()

    def test_scan_rejects_localhost(self, client, auth_headers):
        response = client.post("/api/scan", json={"url": "http://localhost:8000"}, headers=auth_headers)
        assert response.status_code == 422

    def test_scan_rejects_bad_scheme(self, client, auth_headers):
        response = client.post("/api/scan", json={"url": "ftp://example.com"}, headers=auth_headers)
        assert response.status_code == 422

    def test_scan_valid_target_with_mocked_engine(self, client, auth_headers, fake_scan_response):
        with mock.patch("app.api.routes.scans.run_scan", return_value=fake_scan_response):
            response = client.post("/api/scan", json={"url": "example.com"}, headers=auth_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["hostname"] == "example.com"
        assert body["security_score"] == 78
        assert body["https"]["status"] == "PASS"

    def test_scan_unreachable_target_maps_to_502(self, client, auth_headers):
        from app.services.scanner_service import ScanError

        with mock.patch("app.api.routes.scans.run_scan", side_effect=ScanError("unreachable")):
            response = client.post("/api/scan", json={"url": "example.com"}, headers=auth_headers)
        assert response.status_code == 502


class TestScanHistory:
    def _save_a_scan(self, client, auth_headers, fake_scan_response):
        with mock.patch("app.api.routes.scans.run_scan", return_value=fake_scan_response):
            response = client.post("/api/scan/save", json={"url": "https://example.com"}, headers=auth_headers)
        assert response.status_code == 201, response.text
        return response.json()

    def test_save_and_list(self, client, auth_headers, fake_scan_response):
        saved = self._save_a_scan(client, auth_headers, fake_scan_response)
        listing = client.get("/api/scans", headers=auth_headers).json()
        assert listing["total"] >= 1
        assert any(item["hostname"] == saved["hostname"] for item in listing["items"])

    def test_get_single_scan(self, client, auth_headers, fake_scan_response):
        saved = self._save_a_scan(client, auth_headers, fake_scan_response)
        got = client.get(f"/api/scans/{saved['id']}", headers=auth_headers)
        assert got.status_code == 200
        assert got.json()["security_score"] == 78

    def test_delete_scan(self, client, auth_headers, fake_scan_response):
        saved = self._save_a_scan(client, auth_headers, fake_scan_response)
        assert client.delete(f"/api/scans/{saved['id']}", headers=auth_headers).status_code == 204
        assert client.get(f"/api/scans/{saved['id']}", headers=auth_headers).status_code == 404

    def test_history_is_user_scoped(self, client, auth_headers, fake_scan_response):
        saved = self._save_a_scan(client, auth_headers, fake_scan_response)
        other_credentials = {"email": "other-user@example.com", "password": "other-pass-12"}
        client.post("/api/auth/signup", json=other_credentials)
        other_login = client.post("/api/auth/login", json=other_credentials)
        other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
        assert client.get(f"/api/scans/{saved['id']}", headers=other_headers).status_code == 404
        assert client.delete(f"/api/scans/{saved['id']}", headers=other_headers).status_code == 404

    def test_search_filters_history(self, client, auth_headers, fake_scan_response):
        self._save_a_scan(client, auth_headers, fake_scan_response)
        listing = client.get("/api/scans", params={"search": "example.com"}, headers=auth_headers).json()
        assert listing["total"] >= 1
        empty = client.get("/api/scans", params={"search": "notthere.example"}, headers=auth_headers).json()
        assert all("notthere.example" not in item["hostname"] for item in empty["items"])

    def test_stats_endpoint(self, client, auth_headers, fake_scan_response):
        self._save_a_scan(client, auth_headers, fake_scan_response)
        stats = client.get("/api/scans/stats", headers=auth_headers).json()
        assert stats["total_scans"] >= 1
        assert stats["average_score"] == 78
