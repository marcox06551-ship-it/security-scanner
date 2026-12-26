"""Target management request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TargetScopeRead(BaseModel):
    id: int
    scope_type: str
    value: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TargetCreate(BaseModel):
    url: str = Field(min_length=3, max_length=2048, description="Target URL, e.g. https://example.com")
    name: str | None = Field(default=None, max_length=120, description="Optional label for the target")
    description: str | None = Field(default=None, max_length=500)
    scope_paths: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Optional path prefixes (e.g. '/app') that bound future scans",
    )

    model_config = ConfigDict(extra="forbid")


class TargetRead(BaseModel):
    id: int
    name: str
    url: str
    normalized_url: str
    hostname: str
    scheme: str
    port: int | None
    path: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    scopes: list[TargetScopeRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class TargetListResponse(BaseModel):
    items: list[TargetRead]
    total: int
    limit: int
    offset: int
