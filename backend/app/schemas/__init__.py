"""Pydantic schemas shared by the scan API, engine and AI assistant.

Everything the API returns flows through these models, so response shapes stay
consistent and typed end-to-end.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Status = Literal["PASS", "WARNING", "FAIL", "INFO", "MISSING", "ERROR"]

Rating = Literal["Excellent", "Good", "Needs Improvement", "High Risk"]


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255, description="User email address")
    password: str = Field(min_length=8, max_length=128, description="Password (min 8 chars)")
    full_name: str | None = Field(default=None, max_length=120)

    model_config = ConfigDict(extra="forbid")


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(extra="forbid")


class UserRead(BaseModel):
    id: int
    email: str
    full_name: str | None
    disabled: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)

    model_config = ConfigDict(extra="forbid")


class LogoutRequest(BaseModel):
    refresh_token: str | None = Field(default=None, min_length=10)

    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Scans
# ---------------------------------------------------------------------------


class ScanRequest(BaseModel):
    url: str = Field(min_length=3, max_length=2048, description="Target URL, e.g. https://example.com")

    model_config = ConfigDict(extra="forbid")


class TLSInfo(BaseModel):
    status: Status = "INFO"
    issuer: str | None = None
    subject: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    days_until_expiry: int | None = None
    tls_version: str | None = None
    error: str | None = None


class HeaderCheck(BaseModel):
    header: str
    status: Status
    value: str | None = None
    detail: str
    recommendation: str | None = None


class CookieCheck(BaseModel):
    cookie_name: str
    secure: Status
    http_only: Status
    same_site: Status
    same_site_value: str | None = None
    detail: str
    recommendation: str | None = None


class CookieCheckSummary(BaseModel):
    status: Status
    secure: Status
    http_only: Status
    same_site: Status
    cookies: list[CookieCheck] = Field(default_factory=list)
    detail: str


class RedirectHop(BaseModel):
    url: str
    status_code: int | None = None
    location: str | None = None


class HTTPSResult(BaseModel):
    status: Status
    uses_https: bool
    http_to_https_redirect: bool = False
    certificate: TLSInfo | None = None
    detail: str


class HeadersResult(BaseModel):
    status: Status
    checks: list[HeaderCheck]
    present_count: int
    total_count: int


class RedirectResult(BaseModel):
    status: Status
    redirected: bool
    final_url: str
    hop_count: int
    hops: list[RedirectHop] = Field(default_factory=list)
    detail: str


class HTTPAnalysis(BaseModel):
    final_status_code: int | None = None
    response_time_ms: int | None = None
    server: str | None = None
    content_type: str | None = None
    content_length_bytes: int | None = None
    response_headers: dict[str, str] = Field(default_factory=dict)
    body_preview: str | None = None


class Recommendation(BaseModel):
    priority: Literal["high", "medium", "low"]
    title: str
    description: str
    check: str | None = None


class ScanResponse(BaseModel):
    id: int | None = Field(default=None, description="Record id when the scan was saved to history")
    url: str
    normalized_url: str
    hostname: str
    security_score: int = Field(ge=0, le=100)
    rating: Rating
    https: HTTPSResult
    ssl_tls: TLSInfo
    headers: HeadersResult
    cookies: CookieCheckSummary
    redirects: RedirectResult
    http_analysis: HTTPAnalysis
    recommendations: list[Recommendation]
    scan_time: str
    scan_duration_ms: int


class ScanListItem(BaseModel):
    id: int
    url: str
    hostname: str
    security_score: int
    rating: str
    https_status: str | None
    headers_status: str | None
    cookies_status: str | None
    tls_status: str | None
    response_time_ms: int | None
    created_at: datetime
    error: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ScanListResponse(BaseModel):
    items: list[ScanListItem]
    total: int


# ---------------------------------------------------------------------------
# AI assistant
# ---------------------------------------------------------------------------


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000, description="Security question for the AI assistant")
    scan_id: int | None = Field(default=None, description="Optional scan id for extra context")

    model_config = ConfigDict(extra="forbid")


class AssistantAnswer(BaseModel):
    answer: str
    provider: str
    disclaimer: str = (
        "This explanation is educational only and does not prove that the scanned "
        "website is secure. Scans only reflect the configuration visible to a safe, "
        "unauthenticated external check."
    )


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    database: str
    time: datetime


class ErrorResponse(BaseModel):
    detail: str
    code: str | None = None
    request_id: str | None = None


# ---------------------------------------------------------------------------
# Phase 1: targets, audit logs, dashboard (imported last to avoid cycles)
# ---------------------------------------------------------------------------

from app.schemas.audit import AuditLogListResponse, AuditLogRead  # noqa: E402
from app.schemas.target import (  # noqa: E402
    TargetCreate,
    TargetListResponse,
    TargetRead,
    TargetScopeRead,
)


class DashboardStats(BaseModel):
    """Real, user-scoped dashboard metrics built from stored data only."""

    target_count: int
    scan_count: int
    finding_count: int
    last_scan_at: datetime | None = None
    recent_scans: list[ScanListItem] = Field(default_factory=list)
    recent_activity: list[AuditLogRead] = Field(default_factory=list)


__all__ = [
    "AssistantAnswer",
    "AssistantQuestion",
    "AuditLogListResponse",
    "AuditLogRead",
    "CookieCheck",
    "CookieCheckSummary",
    "DashboardStats",
    "ErrorResponse",
    "HTTPAnalysis",
    "HTTPSResult",
    "HeaderCheck",
    "HeadersResult",
    "HealthResponse",
    "LogoutRequest",
    "Recommendation",
    "RedirectHop",
    "RedirectResult",
    "RefreshRequest",
    "ScanListItem",
    "ScanListResponse",
    "ScanRequest",
    "ScanResponse",
    "TLSInfo",
    "TargetCreate",
    "TargetListResponse",
    "TargetRead",
    "TargetScopeRead",
    "TokenPair",
    "UserCreate",
    "UserLogin",
    "UserRead",
]
