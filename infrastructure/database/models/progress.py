"""Modelos SQLAlchemy: Progreso de reproducción"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, UniqueConstraint

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class ProgressModel(Base):
    __tablename__ = "progress"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "media_type", "media_id", name="uq_progress_user_media"
        ),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    media_type = Column(String(50), nullable=False, default="movie")
    media_id = Column(String(36), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=0)
    duration = Column(Integer, nullable=False, default=0)
    is_completed = Column(Boolean, nullable=False, default=False)
    watch_count = Column(Integer, nullable=False, default=0)
    last_watched = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
