"""Modelos SQLAlchemy: Comentarios y optimización"""

import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
)

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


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
    updated_at = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
