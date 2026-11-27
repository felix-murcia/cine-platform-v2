"""Modelo SQLAlchemy de las propuestas."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.proposals.domain.models import ProposalStatus
from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base

_STATUSES = ", ".join(f"'{status.value}'" for status in ProposalStatus)


class ProposalModel(Base):
    __tablename__ = "propuestas"
    __table_args__ = (
        CheckConstraint(f"estado IN ({_STATUSES})", name="ck_propuestas_estado"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    titulo: Mapped[str] = mapped_column(Text)
    estado: Mapped[str] = mapped_column(
        String(20), default=ProposalStatus.PENDING.value
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    username: Mapped[str | None] = mapped_column(String(100))
    notas_admin: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )
