"""Modelos SQLAlchemy: Usuario"""
from sqlalchemy import Column, String, Integer, Boolean, Text, DateTime, UniqueConstraint

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class UserModel(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("oauth_provider", "oauth_id", name="uq_users_oauth"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), nullable=False, unique=True, index=True)
    username = Column(String(100), nullable=False, index=True)
    role = Column(String(50), nullable=False, default="user")
    is_active = Column(Boolean, nullable=False, default=True)
    oauth_provider = Column(String(100), nullable=True)
    oauth_id = Column(String(255), nullable=True)
    avatar_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    last_login = Column(DateTime(timezone=True), nullable=True)
