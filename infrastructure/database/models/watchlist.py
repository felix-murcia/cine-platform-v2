"""Modelos SQLAlchemy: Historial y favoritos"""
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, UniqueConstraint, func

from datetime import datetime, timezone
import uuid

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class WatchHistoryModel(Base):
    __tablename__ = "watch_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    watch_date = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        default=utcnow,
    )
    duration_watched = Column(Integer, nullable=False, default=0)


class FavoriteModel(Base):
    __tablename__ = "favorites"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "media_type", "media_id", name="uq_favorites_user_media"
        ),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class WatchlistItemModel(Base):
    """Contenido marcado para ver después (watchlist), separado de favoritos."""
    __tablename__ = "watchlist_items"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "media_type", "media_id", name="uq_watchlist_items_user_media"
        ),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
