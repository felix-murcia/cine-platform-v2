"""Modelo SQLAlchemy para el historial de optimizaciones."""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class OptimizationHistoryModel(Base):
    """Entrada de historial creada al cerrar una optimización completada."""

    __tablename__ = "optimization_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    job_id: Mapped[str] = mapped_column(String(36), nullable=False)
    torrent_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    torrent_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    movie_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    input_file: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_file: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_filename: Mapped[str | None] = mapped_column(String(500), nullable=True)
    profile: Mapped[str | None] = mapped_column(String(100), nullable=True)
    optimization_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    optimization_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    optimization_duration_seconds: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    original_size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    compression_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
