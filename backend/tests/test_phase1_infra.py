"""Phase 1 infrastructure tests: startup, DB connection, config, migrations, rate limits."""

import os
import sqlite3
import tempfile

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect, text

from app.core.config import Settings, get_settings
from app.database import engine


class TestStartupAndDatabase:
    def test_app_starts_and_health_reports_database(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["database"].startswith("sqlite")
        assert body["environment"] == "testing"

    def test_database_connection_works(self):
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar() == 1

    def test_phase1_routes_registered(self, client):
        openapi = client.get("/openapi.json").json()
        paths = openapi["paths"]
        assert "/api/targets" in paths
        assert "/api/targets/{target_id}" in paths
        assert "/api/dashboard/stats" in paths
        assert "/api/audit-logs" in paths
        assert "/api/auth/logout" in paths

    def test_request_id_header_and_error_envelope(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401
        body = response.json()
        assert body["detail"] == "Not authenticated. Please log in."
        assert body["code"] == "unauthorized"
        assert response.headers.get("X-Request-ID")

    def test_sensitive_auth_endpoint_is_rate_limited(self, client):
        limit = get_settings().rate_limit_auth_requests
        for _ in range(limit):
            assert client.get("/api/auth/me").status_code == 401
        blocked = client.get("/api/auth/me")
        assert blocked.status_code == 429
        assert blocked.json()["code"] == "rate_limited"
        assert blocked.headers.get("Retry-After")


class TestConfiguration:
    def test_defaults_for_development(self, monkeypatch):
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
        monkeypatch.delenv("DATABASE_URL", raising=False)
        settings = Settings(_env_file=None)
        assert settings.environment == "development"
        assert settings.api_prefix == "/api"
        assert settings.effective_celery_broker_url == settings.redis_url

    def test_production_rejects_default_jwt_secret(self):
        from app.core.config import _DEFAULT_JWT_SECRET

        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                environment="production",
                jwt_secret_key=_DEFAULT_JWT_SECRET,
            )

    def test_production_accepts_strong_secret(self):
        settings = Settings(
            _env_file=None,
            environment="production",
            jwt_secret_key="x" * 48,
        )
        assert settings.is_production is True

    def test_postgres_scheme_is_normalised(self):
        settings = Settings(_env_file=None, database_url="postgres://u:p@host:5432/db")
        assert settings.database_url.startswith("postgresql://")
        assert settings.effective_celery_result_backend == settings.redis_url

    def test_cors_origins_are_split_and_trimmed(self):
        settings = Settings(_env_file=None, cors_origins="http://a.test , http://b.test")
        assert settings.cors_origin_list == ["http://a.test", "http://b.test"]

    def test_production_rejects_default_secret_from_env(self, monkeypatch):
        from app.core.config import _DEFAULT_JWT_SECRET

        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("JWT_SECRET_KEY", _DEFAULT_JWT_SECRET)
        monkeypatch.delenv("DATABASE_URL", raising=False)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)


class TestMigrations:
    def _run_upgrade(self, monkeypatch, db_path: str) -> None:
        monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
        get_settings.cache_clear()
        try:
            alembic_cfg = Config("alembic.ini")
            alembic_cfg.set_main_option("script_location", "alembic")
            command.upgrade(alembic_cfg, "head")
        finally:
            get_settings.cache_clear()

    def test_upgrade_creates_all_phase1_tables(self, monkeypatch, tmp_path):
        db_path = str(tmp_path / "fresh.db")
        self._run_upgrade(monkeypatch, db_path)
        # Upgrade again: must be a no-op (idempotent revision).
        self._run_upgrade(monkeypatch, db_path)

        inspector = inspect(create_engine(f"sqlite:///{db_path}"))
        tables = set(inspector.get_table_names())
        assert {
            "users",
            "scans",
            "targets",
            "target_scopes",
            "audit_logs",
            "revoked_tokens",
            "alembic_version",
        } <= tables

        target_indexes = {index["name"] for index in inspector.get_indexes("targets")}
        assert "ix_targets_user_created_at" in target_indexes
        audit_indexes = {index["name"] for index in inspector.get_indexes("audit_logs")}
        assert "ix_audit_logs_user_created_at" in audit_indexes

    def test_upgrade_preserves_legacy_tables_and_data(self, monkeypatch, tmp_path):
        db_path = str(tmp_path / "legacy.db")
        connection = sqlite3.connect(db_path)
        connection.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                email VARCHAR(255) NOT NULL,
                hashed_password VARCHAR(255) NOT NULL,
                full_name VARCHAR(120),
                disabled BOOLEAN NOT NULL DEFAULT 0,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );
            CREATE TABLE scans (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                url VARCHAR(2048) NOT NULL,
                normalized_url VARCHAR(2048) NOT NULL,
                hostname VARCHAR(255) NOT NULL,
                security_score INTEGER NOT NULL,
                rating VARCHAR(24) NOT NULL,
                https_status VARCHAR(16),
                headers_status VARCHAR(16),
                cookies_status VARCHAR(16),
                tls_status VARCHAR(16),
                response_time_ms INTEGER,
                scan_duration_ms INTEGER,
                report JSON NOT NULL,
                error TEXT,
                created_at DATETIME NOT NULL
            );
            INSERT INTO users (email, hashed_password, full_name, disabled, created_at, updated_at)
            VALUES ('legacy@example.com', 'pbkdf2$1$s$h', 'Legacy', 0, '2026-01-01 00:00:00', '2026-01-01 00:00:00');
            """
        )
        connection.commit()
        connection.close()

        self._run_upgrade(monkeypatch, db_path)

        connection = sqlite3.connect(db_path)
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"users", "scans", "targets", "target_scopes", "audit_logs", "revoked_tokens"} <= tables
        assert connection.execute("SELECT email FROM users").fetchone()[0] == "legacy@example.com"
        connection.close()


class TestScanEnginePreserved:
    def test_scanner_package_reexports_engine(self):
        from app import scanner
        from app.services import scanner_service

        assert scanner.run_scan is scanner_service.run_scan
        assert scanner.ScanError is scanner_service.ScanError

    def test_existing_scan_endpoints_still_registered(self, client):
        paths = client.get("/openapi.json").json()["paths"]
        for path in ("/api/scan", "/api/scan/save", "/api/scans", "/api/scans/stats", "/api/assistant/ask"):
            assert path in paths

    def test_reporting_summary_counts_only_report_data(self):
        from app.reporting import summarize_scan

        summary = summarize_scan(
            {
                "hostname": "example.com",
                "security_score": 50,
                "rating": "Needs Improvement",
                "headers": {"checks": [{"status": "PASS"}, {"status": "MISSING"}]},
                "recommendations": [{"title": "Add CSP"}],
            }
        )
        assert summary["headers_passed"] == 1
        assert summary["headers_total"] == 2
        assert summary["finding_count"] == 1
