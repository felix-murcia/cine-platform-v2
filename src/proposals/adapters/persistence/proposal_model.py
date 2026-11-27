"""Modelo SQLAlchemy de las propuestas."""

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    String,
    Text,
)

from src.proposals.domain.models import ProposalStatus
from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base

_STATUSES = ", ".join(f"'{status.value}'" for status in ProposalStatus)


class ProposalModel(Base):
    __tablename__ = "propuestas"
    __table_args__ = (
        CheckConstraint(f"estado IN ({_STATUSES})", name="ck_propuestas_estado"),
    )

    id = Column(String(36), primary_key=True)
    titulo = Column(Text, nullable=False)
    estado = Column(String(20), nullable=False, default=ProposalStatus.PENDING.value)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    username = Column(String(100), nullable=True)
    notas_admin = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
