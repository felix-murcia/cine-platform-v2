"""Modelos SQLAlchemy: Serie y Episode"""
from sqlalchemy import Column, String, Integer, Text, Boolean, Float, DateTime, ForeignKey

from sqlalchemy.orm import relationship
import uuid
from datetime import datetime

from infrastructure.database.models.base import Base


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
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    episodes = relationship("EpisodeModel", back_populates="serie", cascade="all, delete-orphan")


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
    size = Column(Integer, nullable=True)
    imdb_id = Column(String(50), nullable=True)
    plot = Column(Text, nullable=True)
    aired_date = Column(String(50), nullable=True)
    codec = Column(String(50), nullable=True)
    resolution = Column(String(50), nullable=True)
    is_optimized = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    serie = relationship("SerieModel", back_populates="episodes")
