"""Modelos SQLAlchemy: Comentarios y optimización"""
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Float

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class CommentModel(Base):
    __tablename__ = "comments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    username = Column(String(100), nullable=False, default="")
    avatar_url = Column(Text, nullable=True)
    movie_id = Column(String(36), nullable=False, index=True)
    movie_title = Column(String(255), nullable=False, default="")
    tmdb_id = Column(Integer, nullable=True)
    comment_text = Column(Text, nullable=False, default="")
    parent_comment_id = Column(String(36), nullable=True, index=True)
    is_spoiler = Column(Boolean, nullable=False, default=False)
    is_edited = Column(Boolean, nullable=False, default=False)
    likes_count = Column(Integer, nullable=False, default=0)
    replies_count = Column(Integer, nullable=False, default=0)
    is_reported = Column(Boolean, nullable=False, default=False)
    is_hidden = Column(Boolean, nullable=False, default=False)
    hidden_reason = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class OptimizationJobModel(Base):
    __tablename__ = "optimization_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    movie_id = Column(String(36), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="queued")
    profile = Column(String(100), nullable=False, default="")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    result_file_path = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    progress = Column(Float, nullable=False, default=0.0)
    filename = Column(String(500), nullable=True)
    input_path = Column(Text, nullable=True)
    output_path = Column(Text, nullable=True)
    torrent_id = Column(String(100), nullable=True)
    api_process_id = Column(String(100), nullable=True)
    category = Column(String(100), nullable=True)
    eta = Column(Integer, nullable=True)
