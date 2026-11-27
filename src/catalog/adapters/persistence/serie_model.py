"""Modelos SQLAlchemy: Serie y Episode"""

import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from src.shared.kernel.clock import utcnow
from src.shared.persistence.base import Base


class SerieModel(Base):
    __tablename__ = "series"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False, index=True)
    year_start = Column(Integer, nullable=True, index=True)
    year_end = Column(Integer, nullable=True)
    path = Column(Text, nullable=False, default="")
    thumbnail = Column(Text, nullable=True)
    imdb_id = Column(String(50), nullable=True, index=True)
    plot = Column(Text, nullable=True)
    genre = Column(String(100), nullable=True, index=True)
    creator = Column(String(255), nullable=True)
    actors = Column(Text, nullable=True)
    poster = Column(Text, nullable=True)
    imdb_rating = Column(Float, nullable=True)
    total_seasons = Column(Integer, nullable=True)
    trailer_url = Column(Text, nullable=True)
    metadata_source = Column(String(50), nullable=False, default="local")

    # Metadatos del legacy (tabla catalog) alineados en V2
    director = Column(String(255), nullable=True)
    runtime = Column(Integer, nullable=True)
    country = Column(String(100), nullable=True)
    language = Column(String(50), nullable=True)
    awards = Column(Text, nullable=True)
    box_office = Column(String(100), nullable=True)
    rated = Column(String(10), nullable=True)
    released = Column(String(50), nullable=True)
    writer = Column(String(1000), nullable=True)
    plot_es = Column(Text, nullable=True)
    metascore = Column(Integer, nullable=True)
    imdb_votes = Column(String(20), nullable=True)
    original_title = Column(String(500), nullable=True)
    budget = Column(String(100), nullable=True)
    tagline = Column(Text, nullable=True)
    popularity_rank = Column(Integer, nullable=True)
    opening_weekend = Column(String(100), nullable=True)
    quality = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)
    omdb_enriched = Column(Boolean, nullable=False, default=False)
    ratings = Column(JSONB, nullable=True)
    keywords = Column(JSONB, nullable=True)
    filming_locations = Column(JSONB, nullable=True)
    full_response = Column(JSONB, nullable=True)
    hero_image = Column(LargeBinary, nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    episodes = relationship(
        "EpisodeModel", back_populates="serie", cascade="all, delete-orphan"
    )


class EpisodeModel(Base):
    __tablename__ = "episodes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    serie_id = Column(String(36), ForeignKey("series.id"), nullable=False, index=True)
    season = Column(Integer, nullable=False, default=1)
    episode_number = Column(Integer, nullable=False, default=1)
    title = Column(String(255), nullable=False, default="")
    path = Column(Text, nullable=False, default="")
    filename = Column(String(255), nullable=False, default="")
    thumbnail = Column(Text, nullable=True)
    duration = Column(Integer, nullable=True)
    size = Column(BigInteger, nullable=True)
    imdb_id = Column(String(50), nullable=True)
    plot = Column(Text, nullable=True)
    aired_date = Column(String(50), nullable=True)
    codec = Column(String(50), nullable=True)
    resolution = Column(String(50), nullable=True)
    is_optimized = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    serie = relationship("SerieModel", back_populates="episodes")
