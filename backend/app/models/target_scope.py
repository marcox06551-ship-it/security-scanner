"""Target scope model: the explicit boundaries a future scan may cover."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import utcnow


class TargetScope(Base):
    """One authorized scope entry for a target (its domain or a path prefix)."""

    __tablename__ = "target_scopes"
    __table_args__ = (
        UniqueConstraint("target_id", "scope_type", "value", name="uq_target_scopes_target_type_value"),
        Index("ix_target_scopes_target_id", "target_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target_id: Mapped[int] = mapped_column(
        ForeignKey("targets.id", ondelete="CASCADE"), nullable=False
    )
    scope_type: Mapped[str] = mapped_column(String(16), nullable=False)  # "domain" | "path"
    value: Mapped[str] = mapped_column(String(2048), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    target: Mapped["Target"] = relationship("Target", back_populates="scopes")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover
        return f"<TargetScope {self.scope_type}:{self.value}>"
