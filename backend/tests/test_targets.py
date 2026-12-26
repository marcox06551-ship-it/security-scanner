"""Phase 1 target management tests: CRUD, validation, SSRF rules, isolation."""

import uuid
from unittest import mock

import pytest

from app.core.url_validator import URLValidationError

PUBLIC_IP = "93.184.216.34"


@pytest.fixture(autouse=True)
def _mock_dns(monkeypatch):
    """Deterministic DNS for tests: public domains resolve, `.invalid` does not."""

    def fake_resolve(hostname: str) -> list[str]:
        if hostname.endswith(".invalid") or hostname == "does-not-exist.example":
            raise URLValidationError(f"The hostname '{hostname}' could not be resolved.")
        return [PUBLIC_IP]

    monkeypatch.setattr("app.core.url_validator.resolve_hostname_addresses", fake_resolve)


def _signup_and_headers(client, prefix: str = "targets") -> tuple[dict[str, str], str]:
    email = f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"
    creds = {"email": email, "password": "Str0ngPassw0rd"}
    assert client.post("/api/auth/signup", json=creds).status_code == 201
    tokens = client.post("/api/auth/login", json=creds).json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}, email


class TestTargetCreation:
    def test_create_target_returns_201_with_default_domain_scope(self, client):
        headers, _ = _signup_and_headers(client)
        response = client.post(
            "/api/targets",
            json={"url": "https://Example.com/app", "name": "Example", "scope_paths": ["/app", "/app/"]},
            headers=headers,
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["normalized_url"] == "https://example.com/app"
        assert body["hostname"] == "example.com"
        assert body["name"] == "Example"
        scope_values = {(scope["scope_type"], scope["value"]) for scope in body["scopes"]}
        assert ("domain", "example.com") in scope_values
        assert ("path", "/app") in scope_values

    def test_target_creation_does_not_run_a_scan(self, client):
        headers, _ = _signup_and_headers(client)
        with mock.patch("app.services.scanner_service.run_scan") as scan_mock:
            response = client.post("/api/targets", json={"url": "https://example.com"}, headers=headers)
        assert response.status_code == 201, response.text
        scan_mock.assert_not_called()
        scans = client.get("/api/scans", headers=headers).json()
        assert scans["total"] == 0

    def test_duplicate_target_rejected(self, client):
        headers, _ = _signup_and_headers(client)
        assert client.post("/api/targets", json={"url": "https://example.com"}, headers=headers).status_code == 201
        duplicate = client.post("/api/targets", json={"url": "https://EXAMPLE.com/"}, headers=headers)
        assert duplicate.status_code == 409
        assert duplicate.json()["code"] == "target_exists"

    def test_invalid_scope_path_rejected(self, client):
        headers, _ = _signup_and_headers(client)
        assert client.post("/api/targets", json={"url": "https://example.com", "scope_paths": ["app"]}, headers=headers).status_code == 422
        assert client.post("/api/targets", json={"url": "https://example.com", "scope_paths": ["/../etc"]}, headers=headers).status_code == 422

    @pytest.mark.parametrize(
        "bad_url",
        [
            "http://localhost",
            "http://localhost:8000",
            "http://127.0.0.1",
            "http://127.5.4.3",
            "http://0.0.0.0",
            "http://[::1]",
            "http://10.0.0.5",
            "http://172.16.0.9",
            "http://192.168.1.50",
            "http://169.254.169.254",
            "http://100.64.1.1",
            "http://metadata.google.internal",
            "http://metadata.goog",
            "http://example.internal",
            "http://intranet",
            "ftp://example.com",
            "file:///etc/passwd",
            "javascript:alert(1)",
            "data:text/html,x",
            "https://user:pass@example.com",
            "https://example.com:22",
            "https://exa mple.com",
            "https://-bad.example.com",
            "https://example.com.evil invalid",
            "https://does-not-exist.example",
            "https://2130706433",
        ],
    )
    def test_invalid_target_urls_rejected_without_scan(self, client, bad_url):
        headers, _ = _signup_and_headers(client)
        with mock.patch("app.services.scanner_service.run_scan") as scan_mock:
            response = client.post("/api/targets", json={"url": bad_url}, headers=headers)
        assert response.status_code == 422, f"{bad_url!r} -> {response.status_code} {response.text}"
        assert response.json()["code"] == "invalid_target_url"
        scan_mock.assert_not_called()

    def test_empty_url_fails_request_validation(self, client):
        headers, _ = _signup_and_headers(client)
        response = client.post("/api/targets", json={"url": ""}, headers=headers)
        assert response.status_code == 422
        assert response.json()["code"] == "validation_error"
        assert "errors" in response.json()

    def test_private_destination_rejected(self, client):
        headers, _ = _signup_and_headers(client)
        response = client.post("/api/targets", json={"url": "http://10.1.2.3"}, headers=headers)
        assert response.status_code == 422
        assert "blocked" in response.json()["detail"].lower() or "private" in response.json()["detail"].lower()


class TestTargetListingAndViewing:
    def test_list_and_view_own_targets(self, client):
        headers, _ = _signup_and_headers(client)
        created = client.post("/api/targets", json={"url": "https://example.com", "name": "Example"}, headers=headers).json()
        client.post("/api/targets", json={"url": "https://www.example.com"}, headers=headers)

        listing = client.get("/api/targets", headers=headers)
        assert listing.status_code == 200
        body = listing.json()
        assert body["total"] == 2
        assert len(body["items"]) == 2

        filtered = client.get("/api/targets", params={"search": "www.example"}, headers=headers).json()
        assert filtered["total"] == 1
        assert filtered["items"][0]["hostname"] == "www.example.com"

        viewed = client.get(f"/api/targets/{created['id']}", headers=headers)
        assert viewed.status_code == 200
        assert viewed.json()["id"] == created["id"]
        assert viewed.json()["scopes"]

    def test_missing_target_returns_404(self, client):
        headers, _ = _signup_and_headers(client)
        assert client.get("/api/targets/999999", headers=headers).status_code == 404


class TestTargetDeletionAndIsolation:
    def test_delete_own_target(self, client):
        headers, _ = _signup_and_headers(client)
        created = client.post("/api/targets", json={"url": "https://example.com"}, headers=headers).json()
        assert client.delete(f"/api/targets/{created['id']}", headers=headers).status_code == 204
        assert client.get(f"/api/targets/{created['id']}", headers=headers).status_code == 404
        assert client.get("/api/targets", headers=headers).json()["total"] == 0

    def test_cross_user_access_is_blocked(self, client):
        owner_headers, _ = _signup_and_headers(client, "owner")
        other_headers, _ = _signup_and_headers(client, "other")
        created = client.post("/api/targets", json={"url": "https://example.com"}, headers=owner_headers).json()

        # Other user cannot see it in lists, view it or delete it.
        assert client.get("/api/targets", headers=other_headers).json()["total"] == 0
        assert client.get(f"/api/targets/{created['id']}", headers=other_headers).status_code == 404
        assert client.delete(f"/api/targets/{created['id']}", headers=other_headers).status_code == 404
        # Owner still has it.
        assert client.get(f"/api/targets/{created['id']}", headers=owner_headers).status_code == 200

    def test_audit_log_records_target_events(self, client):
        headers, _ = _signup_and_headers(client)
        created = client.post("/api/targets", json={"url": "https://example.com"}, headers=headers).json()
        client.delete(f"/api/targets/{created['id']}", headers=headers)
        logs = client.get("/api/audit-logs", headers=headers).json()
        actions = [item["action"] for item in logs["items"]]
        assert "target.created" in actions
        assert "target.deleted" in actions
        # Logs are user-scoped: another user sees none of these.
        other_headers, _ = _signup_and_headers(client, "audit-other")
        other_logs = client.get("/api/audit-logs", headers=other_headers).json()["items"]
        assert all(item["action"] != "target.deleted" for item in other_logs)


class TestDashboardStats:
    def test_dashboard_stats_are_real_and_user_scoped(self, client):
        headers, _ = _signup_and_headers(client)
        fresh = client.get("/api/dashboard/stats", headers=headers).json()
        assert fresh["target_count"] == 0
        assert fresh["scan_count"] == 0
        assert fresh["finding_count"] == 0
        assert fresh["recent_scans"] == []

        client.post("/api/targets", json={"url": "https://example.com"}, headers=headers)
        stats = client.get("/api/dashboard/stats", headers=headers).json()
        assert stats["target_count"] == 1
        assert any(item["action"] == "target.created" for item in stats["recent_activity"])

        other_headers, _ = _signup_and_headers(client, "dash-other")
        assert client.get("/api/dashboard/stats", headers=other_headers).json()["target_count"] == 0
