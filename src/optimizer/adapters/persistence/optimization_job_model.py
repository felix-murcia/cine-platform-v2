"""Trabajo de optimización."""

import uuid

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
)

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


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
