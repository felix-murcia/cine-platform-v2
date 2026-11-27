"""Modelo SQLAlchemy: Refresh token (sesión, Fase 8 de Sprint A)"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import Column, DateTime, Index, String

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class RefreshTokenModel(Base):
    """Refresh token opaco y hasheado, con rotación y familias.

    Una familia (family_id) agrupa los refresh tokens emitidos a partir de un
    mismo login. La rotación invalida el usado y emite uno nuevo en la misma
    familia. Si se reutiliza un refresh ya revocado, se revoca toda la familia.
    """

    __tablename__ = "refresh_tokens"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    token_hash = Column(String(255), nullable=False, unique=True, index=True)
    jti = Column(String(36), nullable=False, unique=True, index=True)
    family_id = Column(String(36), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    __table_args__ = (Index("ix_refresh_tokens_user_expires", "user_id", "expires_at"),)

    def is_expired(self) -> bool:
        return datetime.now(UTC) > self.expires_at

    def is_revoked(self) -> bool:
        return self.revoked_at is not None
