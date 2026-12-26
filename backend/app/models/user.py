"""User model."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import utcnow


class User(Base):
    """Registered application user."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(120))
    disabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    scans: Mapped[list["ScanRecord"]] = relationship(  # noqa: F821
        "ScanRecord",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="ScanRecord.created_at.desc()",
    )
    targets: Mapped[list["Target"]] = relationship(  # noqa: F821
        "Target",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Target.created_at.desc()",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        "AuditLog",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="AuditLog.created_at.desc()",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.email}>"
