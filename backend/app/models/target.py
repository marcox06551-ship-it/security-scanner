"""Target model: an authorized website that a user may scan in later phases."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import utcnow


class Target(Base):
    """A registered scan target, owned by exactly one user."""

    __tablename__ = "targets"
    __table_args__ = (
        UniqueConstraint("user_id", "normalized_url", name="uq_targets_user_normalized_url"),
        Index("ix_targets_user_created_at", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    normalized_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    hostname: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    scheme: Mapped[str] = mapped_column(String(8), nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    path: Mapped[str] = mapped_column(String(2048), nullable=False, default="/")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="targets")  # noqa: F821
    scopes: Mapped[list["TargetScope"]] = relationship(  # noqa: F821
        "TargetScope",
        back_populates="target",
        cascade="all, delete-orphan",
        order_by="TargetScope.id",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Target {self.id} {self.normalized_url} user={self.user_id}>"
