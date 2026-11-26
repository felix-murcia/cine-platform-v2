"""Modelo SQLAlchemy para el historial de optimizaciones."""
import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Float, Integer, String, Text

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class OptimizationHistoryModel(Base):
    """Entrada de historial creada al cerrar una optimización completada."""

    __tablename__ = "optimization_history"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = Column(String(36), nullable=False)
    torrent_id = Column(String(100), nullable=True)
    torrent_name = Column(String(500), nullable=True)
    movie_name = Column(String(500), nullable=True)
    category = Column(String(100), nullable=True)
    input_file = Column(Text, nullable=True)
    output_file = Column(Text, nullable=True)
    output_filename = Column(String(500), nullable=True)
    profile = Column(String(100), nullable=True)
    optimization_start = Column(DateTime(timezone=True), nullable=True)
    optimization_end = Column(DateTime(timezone=True), nullable=True)
    optimization_duration_seconds = Column(Integer, nullable=True)
    status = Column(String(50), nullable=False)
    error_message = Column(Text, nullable=True)
    file_size_bytes = Column(BigInteger, nullable=True)
    original_size_bytes = Column(BigInteger, nullable=True)
    compression_ratio = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
