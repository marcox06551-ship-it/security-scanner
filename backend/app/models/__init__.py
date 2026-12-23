"""Database models: users and scan records."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    """Current UTC time (naive, stored as UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    """Registered application user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(120))
    disabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    scans: Mapped[list["ScanRecord"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="ScanRecord.created_at.desc()",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.email}>"


class ScanRecord(Base):
    """A completed (or failed) scan owned by a user."""

    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    normalized_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    security_score: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[str] = mapped_column(String(24), nullable=False)
    https_status: Mapped[str | None] = mapped_column(String(16))
    headers_status: Mapped[str | None] = mapped_column(String(16))
    cookies_status: Mapped[str | None] = mapped_column(String(16))
    tls_status: Mapped[str | None] = mapped_column(String(16))
    response_time_ms: Mapped[int | None] = mapped_column(Integer)
    scan_duration_ms: Mapped[int | None] = mapped_column(Integer)
    report: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True, nullable=False)

    user: Mapped[User] = relationship(back_populates="scans")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ScanRecord {self.id} {self.hostname} score={self.security_score}>"
