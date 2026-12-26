"""Application configuration.

All secrets and tunables come from environment variables (optionally a local
`.env` file that is NOT committed to version control). See `.env.example`.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_JWT_SECRET = "CHANGE-ME-generate-a-real-secret-before-deploying"


class Settings(BaseSettings):
    """Application settings loaded from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "SecureScan API"
    app_version: str = "2.0.0-phase1"
    environment: Literal["development", "production", "testing"] = "development"
    debug: bool = True
    api_prefix: str = "/api"
    log_level: str = "INFO"
    log_json: bool = False

    # --- CORS ---
    # Comma-separated list of allowed browser origins (no trailing slash).
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # --- Database ---
    # SQLite for local development; PostgreSQL in Docker/production.
    database_url: str = "sqlite:///./securescan.db"

    # --- JWT authentication ---
    jwt_secret_key: str = Field(default=_DEFAULT_JWT_SECRET, min_length=16)
    jwt_algorithm: Literal["HS256", "HS512"] = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14

    # --- Redis / Celery (background jobs + shared rate-limit store) ---
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str | None = None
    celery_result_backend: str | None = None
    rate_limit_backend: Literal["memory", "redis"] = "memory"

    # --- Scanner engine ---
    scan_request_timeout_seconds: float = 10.0
    scan_connect_timeout_seconds: float = 5.0
    scan_max_redirects: int = 3
    scan_max_response_bytes: int = 300_000
    scan_user_agent: str = (
        "Mozilla/5.0 (compatible; SecureScan/2.0; +https://securescan.local/bot)"
    )
    # Minimum delay applied per HTTP request so scans stay low-impact.
    scan_politeness_delay_seconds: float = 0.15
    # Custom DNS resolver for SSRF protection. Set on hosts where it can bind
    # to loopback; when None the OS resolver is used and private targets are
    # rejected by policy instead.
    scan_dns_resolver: str | None = None

    # --- Rate limiting ---
    rate_limit_scan_requests: int = 8
    rate_limit_scan_window_seconds: int = 60
    rate_limit_auth_requests: int = 10
    rate_limit_auth_window_seconds: int = 300
    rate_limit_assistant_requests: int = 20
    rate_limit_assistant_window_seconds: int = 60
    rate_limit_targets_requests: int = 30
    rate_limit_targets_window_seconds: int = 60
    # Only enable behind a trusted reverse proxy that sets X-Forwarded-For.
    trust_proxy_headers: bool = False

    # --- AI assistant ---
    ai_provider: Literal["local", "openai"] = "local"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    @field_validator("cors_origins")
    @classmethod
    def _strip_spaces(cls, value: str) -> str:
        return ",".join(origin.strip() for origin in value.split(","))

    @field_validator("database_url")
    @classmethod
    def _upgrade_postgres_scheme(cls, value: str) -> str:
        """Accept `postgres://` scheme used by some managed providers."""
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql://", 1)
        return value

    @model_validator(mode="after")
    def _forbid_default_secret_in_production(self) -> "Settings":
        """Refuse to start production with the placeholder JWT secret."""
        if self.environment == "production" and self.jwt_secret_key == _DEFAULT_JWT_SECRET:
            raise ValueError(
                "JWT_SECRET_KEY must be set to a strong secret when ENVIRONMENT=production."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin for origin in self.cors_origins.split(",") if origin]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def effective_celery_broker_url(self) -> str:
        return self.celery_broker_url or self.redis_url

    @property
    def effective_celery_result_backend(self) -> str:
        return self.celery_result_backend or self.redis_url


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
