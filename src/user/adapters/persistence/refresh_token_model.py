"""Modelo SQLAlchemy: Refresh token (sesión, Fase 8 de Sprint A)"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class RefreshTokenModel(Base):
    """Refresh token opaco y hasheado, con rotación y familias.

    Una familia (family_id) agrupa los refresh tokens emitidos a partir de un
    mismo login. La rotación invalida el usado y emite uno nuevo en la misma
    familia. Si se reutiliza un refresh ya revocado, se revoca toda la familia.
    """

    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    jti: Mapped[str] = mapped_column(
        String(36), nullable=False, unique=True, index=True
    )
    family_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    __table_args__ = (Index("ix_refresh_tokens_user_expires", "user_id", "expires_at"),)

    def is_expired(self) -> bool:
        return datetime.now(UTC) > self.expires_at

    def is_revoked(self) -> bool:
        return self.revoked_at is not None
