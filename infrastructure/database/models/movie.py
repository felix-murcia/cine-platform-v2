"""Modelo SQLAlchemy: Movie"""
from sqlalchemy import Column, String, Integer, Boolean, Text, Float, DateTime, BigInteger

from datetime import datetime
import uuid

from infrastructure.database.models.base import Base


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
    poster_image = Column(Text, nullable=True)  # base64 encoded AVIF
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
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
