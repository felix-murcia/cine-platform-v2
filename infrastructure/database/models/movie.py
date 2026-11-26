"""Modelo SQLAlchemy: Movie"""
from sqlalchemy import (
    case,
    null,
    or_,
    Column,
    String,
    Integer,
    Boolean,
    Text,
    Float,
    DateTime,
    BigInteger,
    LargeBinary,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import column_property

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base
from src.shared.kernel.clock import utcnow


class MovieModel(Base):
    __tablename__ = "movies"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False, index=True)
    year = Column(Integer, nullable=True, index=True)
    path = Column(Text, nullable=False, default="")
    filename = Column(String(255), nullable=False, default="")
    thumbnail = Column(Text, nullable=True)
    duration = Column(Integer, nullable=True)
    size = Column(BigInteger, nullable=True)
    imdb_id = Column(String(50), nullable=True, index=True)
    plot = Column(Text, nullable=True)
    genre = Column(String(100), nullable=True, index=True)
    director = Column(String(255), nullable=True)
    actors = Column(Text, nullable=True)
    poster = Column(Text, nullable=True)
    poster_image = Column(LargeBinary, nullable=True)  # AVIF binario (legacy: BYTEA)
    poster_mime = Column(String(50), nullable=True)
    imdb_rating = Column(Float, nullable=True)
    runtime = Column(Integer, nullable=True)
    language = Column(String(50), nullable=True)
    country = Column(String(100), nullable=True)
    awards = Column(Text, nullable=True)
    box_office = Column(String(100), nullable=True)
    production = Column(String(255), nullable=True)
    codec = Column(String(50), nullable=True)
    resolution = Column(String(50), nullable=True)
    is_optimized = Column(Boolean, nullable=False, default=False)
    optimized_profile = Column(String(100), nullable=True)
    metadata_source = Column(String(50), nullable=False, default="local")
    trailer_url = Column(Text, nullable=True)

    # Metadatos del legacy (tabla catalog) alineados en V2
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
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


# Los listados difieren las columnas del póster y leen solo estas expresiones,
# para no traer el base64 de cada película.
_INCRUSTADO = or_(
    MovieModel.poster_image.isnot(None), MovieModel.poster.like("data:%")
)
MovieModel.has_embedded_poster = column_property(_INCRUSTADO)
MovieModel.external_poster_url = column_property(
    case((_INCRUSTADO, null()), else_=MovieModel.poster)
)

