"""Modelos SQLAlchemy: Historial y favoritos"""
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base


class WatchHistoryModel(Base):
    __tablename__ = "watch_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    watch_date = Column(DateTime, nullable=False, default=datetime.utcnow)
    duration_watched = Column(Integer, nullable=False, default=0)


class FavoriteModel(Base):
    __tablename__ = "favorites"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
