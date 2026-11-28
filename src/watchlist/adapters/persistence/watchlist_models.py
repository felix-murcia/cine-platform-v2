"""Modelos SQLAlchemy: Historial y favoritos"""

import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class WatchHistoryModel(Base):
    __tablename__ = "watch_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    media_type: Mapped[str] = mapped_column(String(50), nullable=False, default="movie")
    media_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    watch_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=utcnow,
    )
    duration_watched: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class FavoriteModel(Base):
    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "media_type", "media_id", name="uq_favorites_user_media"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    media_type: Mapped[str] = mapped_column(String(50), nullable=False, default="movie")
    media_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class WatchlistItemModel(Base):
    """Contenido marcado para ver después (watchlist), separado de favoritos."""

    __tablename__ = "watchlist_items"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "media_type", "media_id", name="uq_watchlist_items_user_media"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    media_type: Mapped[str] = mapped_column(String(50), nullable=False, default="movie")
    media_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
