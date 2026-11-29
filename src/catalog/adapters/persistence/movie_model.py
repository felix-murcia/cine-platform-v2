"""Modelo SQLAlchemy: Movie"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    Integer,
    LargeBinary,
    String,
    Text,
    case,
    null,
    or_,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, column_property, mapped_column

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class MovieModel(Base):
    __tablename__ = "movies"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    # Nula sin archivo: la restricción única admite varias.
    path: Mapped[str | None] = mapped_column(Text, nullable=True)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    thumbnail: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    imdb_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    plot: Mapped[str | None] = mapped_column(Text, nullable=True)
    genre: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    director: Mapped[str | None] = mapped_column(String(255), nullable=True)
    actors: Mapped[str | None] = mapped_column(Text, nullable=True)
    poster: Mapped[str | None] = mapped_column(Text, nullable=True)
    poster_image: Mapped[bytes | None] = mapped_column(
        LargeBinary, nullable=True
    )  # AVIF binario (legacy: BYTEA)
    poster_mime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    imdb_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    runtime: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    awards: Mapped[str | None] = mapped_column(Text, nullable=True)
    box_office: Mapped[str | None] = mapped_column(String(100), nullable=True)
    production: Mapped[str | None] = mapped_column(String(255), nullable=True)
    codec: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolution: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_optimized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    optimized_profile: Mapped[str | None] = mapped_column(String(100), nullable=True)
    metadata_source: Mapped[str] = mapped_column(
        String(50), nullable=False, default="local"
    )
    trailer_url: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Metadatos del legacy (tabla catalog) alineados en V2
    rated: Mapped[str | None] = mapped_column(String(10), nullable=True)
    released: Mapped[str | None] = mapped_column(String(50), nullable=True)
    writer: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    plot_es: Mapped[str | None] = mapped_column(Text, nullable=True)
    metascore: Mapped[int | None] = mapped_column(Integer, nullable=True)
    imdb_votes: Mapped[str | None] = mapped_column(String(20), nullable=True)
    original_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    budget: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tagline: Mapped[str | None] = mapped_column(Text, nullable=True)
    popularity_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    opening_weekend: Mapped[str | None] = mapped_column(String(100), nullable=True)
    quality: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    omdb_enriched: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ratings: Mapped[Any] = mapped_column(JSONB, nullable=True)
    keywords: Mapped[Any] = mapped_column(JSONB, nullable=True)
    filming_locations: Mapped[Any] = mapped_column(JSONB, nullable=True)
    full_response: Mapped[Any] = mapped_column(JSONB, nullable=True)
    hero_image: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


# Los listados difieren las columnas del póster y leen solo estas expresiones,
# para no traer el base64 de cada película.
_INCRUSTADO = or_(MovieModel.poster_image.isnot(None), MovieModel.poster.like("data:%"))
MovieModel.has_embedded_poster = column_property(_INCRUSTADO)
MovieModel.external_poster_url = column_property(
    case((_INCRUSTADO, null()), else_=MovieModel.poster)
)
