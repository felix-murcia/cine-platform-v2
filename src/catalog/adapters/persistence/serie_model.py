"""Modelos SQLAlchemy: Serie y Episode"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class SerieModel(Base):
    __tablename__ = "series"
    __table_args__ = (UniqueConstraint("imdb_id", name="unique_series_imdb_id"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    year_start: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    year_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Nula sin archivo: la restricción única admite varias.
    path: Mapped[str | None] = mapped_column(Text, nullable=True)
    thumbnail: Mapped[str | None] = mapped_column(Text, nullable=True)
    imdb_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    plot: Mapped[str | None] = mapped_column(Text, nullable=True)
    genre: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    creator: Mapped[str | None] = mapped_column(String(255), nullable=True)
    actors: Mapped[str | None] = mapped_column(Text, nullable=True)
    poster: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Imagen servida por la API; `poster` conserva la URL de origen.
    poster_image: Mapped[bytes | None] = mapped_column(
        LargeBinary, nullable=True, deferred=True
    )
    poster_mime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    imdb_rating: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_seasons: Mapped[int | None] = mapped_column(Integer, nullable=True)
    trailer_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_source: Mapped[str] = mapped_column(
        String(50), nullable=False, default="local"
    )

    # Metadatos del legacy (tabla catalog) alineados en V2
    director: Mapped[str | None] = mapped_column(String(255), nullable=True)
    runtime: Mapped[int | None] = mapped_column(Integer, nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    awards: Mapped[str | None] = mapped_column(Text, nullable=True)
    box_office: Mapped[str | None] = mapped_column(String(100), nullable=True)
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

    episodes: Mapped[list["EpisodeModel"]] = relationship(
        "EpisodeModel", back_populates="serie", cascade="all, delete-orphan"
    )


class EpisodeModel(Base):
    __tablename__ = "episodes"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    serie_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("series.id"), nullable=False, index=True
    )
    season: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    episode_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    path: Mapped[str] = mapped_column(Text, nullable=False, default="")
    filename: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    thumbnail: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration: Mapped[int | None] = mapped_column(Integer, nullable=True)
    size: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    imdb_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    plot: Mapped[str | None] = mapped_column(Text, nullable=True)
    aired_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    codec: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolution: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_optimized: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    serie: Mapped["SerieModel"] = relationship("SerieModel", back_populates="episodes")
