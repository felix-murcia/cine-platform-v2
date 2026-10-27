"""Modelos del dominio del catálogo"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID


@dataclass
class Movie:
    """Entidad que representa una película en el catálogo"""
    id: Optional[UUID] = None
    title: str = ""
    year: Optional[int] = None
    path: str = ""
    filename: str = ""
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    size: Optional[int] = None
    imdb_id: Optional[str] = None
    plot: Optional[str] = None
    genre: Optional[str] = None
    director: Optional[str] = None
    actors: Optional[str] = None
    poster: Optional[str] = None
    imdb_rating: Optional[float] = None
    runtime: Optional[int] = None
    language: Optional[str] = None
    country: Optional[str] = None
    awards: Optional[str] = None
    box_office: Optional[str] = None
    production: Optional[str] = None
    codec: Optional[str] = None
    resolution: Optional[str] = None
    is_optimized: bool = False
    optimized_profile: Optional[str] = None
    metadata_source: str = "local"

    def title_clean(self) -> str:
        import re
        title = self.title
        title = re.sub(r'\s*\(\d{4}\)\s*', '', title)
        title = title.replace('-optimized', '').strip()
        return title

    def display_title(self) -> str:
        if self.year:
            return f"{self.title_clean()} ({self.year})"
        return self.title_clean()

    def is_playable(self) -> bool:
        """True si existe un archivo asociado que permite reproducir."""
        return bool(self.path and self.path.strip())


@dataclass
class Episode:
    """Entidad que representa un episodio de una serie"""
    id: Optional[UUID] = None
    serie_id: Optional[UUID] = None
    season: int = 1
    episode_number: int = 1
    title: str = ""
    path: str = ""
    filename: str = ""
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    size: Optional[int] = None
    imdb_id: Optional[str] = None
    plot: Optional[str] = None
    aired_date: Optional[str] = None
    codec: Optional[str] = None
    resolution: Optional[str] = None
    is_optimized: bool = False

    def display_title(self) -> str:
        return f"S{self.season:02d}E{self.episode_number:02d} - {self.title}"


@dataclass
class Serie:
    """Entidad que representa una serie de TV"""
    id: Optional[UUID] = None
    name: str = ""
    year_start: Optional[int] = None
    year_end: Optional[int] = None
    path: str = ""
    thumbnail: Optional[str] = None
    imdb_id: Optional[str] = None
    plot: Optional[str] = None
    genre: Optional[str] = None
    creator: Optional[str] = None
    actors: Optional[str] = None
    poster: Optional[str] = None
    imdb_rating: Optional[float] = None
    total_seasons: Optional[int] = None
    episodes: List[Episode] = field(default_factory=list)

    def display_title(self) -> str:
        if self.year_start:
            if self.year_end and self.year_end != self.year_start:
                return f"{self.name} ({self.year_start}-{self.year_end})"
            return f"{self.name} ({self.year_start})"
        return self.name

    def get_episodes_by_season(self, season: int) -> List[Episode]:
        return sorted(
            [ep for ep in self.episodes if ep.season == season],
            key=lambda e: e.episode_number
        )