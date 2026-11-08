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
    created_at: Optional[datetime] = None
    trailer_url: Optional[str] = None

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

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_title(self, value: str) -> None:
        self.title = (value or "").strip()

    def update_year(self, value) -> None:
        self.year = int(value) if value is not None else None

    def update_path(self, value: str) -> None:
        self.path = value or ""

    def update_filename(self, value: str) -> None:
        self.filename = value or ""

    def update_thumbnail(self, value) -> None:
        self.thumbnail = value

    def update_duration(self, value) -> None:
        self.duration = int(value) if value is not None else None

    def update_size(self, value) -> None:
        self.size = int(value) if value is not None else None

    def update_imdb_id(self, value) -> None:
        self.imdb_id = value

    def update_plot(self, value) -> None:
        self.plot = value

    def update_genre(self, value) -> None:
        self.genre = value

    def update_director(self, value) -> None:
        self.director = value

    def update_actors(self, value) -> None:
        self.actors = value

    def update_poster(self, value) -> None:
        self.poster = value

    def update_imdb_rating(self, value) -> None:
        self.imdb_rating = float(value) if value is not None else None

    def update_runtime(self, value) -> None:
        self.runtime = int(value) if value is not None else None

    def update_language(self, value) -> None:
        self.language = value

    def update_country(self, value) -> None:
        self.country = value

    def update_awards(self, value) -> None:
        self.awards = value

    def update_box_office(self, value) -> None:
        self.box_office = value

    def update_production(self, value) -> None:
        self.production = value

    def update_codec(self, value) -> None:
        self.codec = value

    def update_resolution(self, value) -> None:
        self.resolution = value

    def update_is_optimized(self, value: bool) -> None:
        self.is_optimized = bool(value)

    def update_optimized_profile(self, value) -> None:
        self.optimized_profile = value

    def update_metadata_source(self, value: str) -> None:
        self.metadata_source = value or "local"

    def update_trailer_url(self, value) -> None:
        self.trailer_url = value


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
    created_at: Optional[datetime] = None
    episodes: List[Episode] = field(default_factory=list)
    trailer_url: Optional[str] = None
    metadata_source: str = "local"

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

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_name(self, value: str) -> None:
        self.name = (value or "").strip()

    def update_year_start(self, value) -> None:
        self.year_start = int(value) if value is not None else None

    def update_year_end(self, value) -> None:
        self.year_end = int(value) if value is not None else None

    def update_path(self, value: str) -> None:
        self.path = value or ""

    def update_thumbnail(self, value) -> None:
        self.thumbnail = value

    def update_imdb_id(self, value) -> None:
        self.imdb_id = value

    def update_plot(self, value) -> None:
        self.plot = value

    def update_genre(self, value) -> None:
        self.genre = value

    def update_creator(self, value) -> None:
        self.creator = value

    def update_actors(self, value) -> None:
        self.actors = value

    def update_poster(self, value) -> None:
        self.poster = value

    def update_imdb_rating(self, value) -> None:
        self.imdb_rating = float(value) if value is not None else None

    def update_total_seasons(self, value) -> None:
        self.total_seasons = int(value) if value is not None else None

    def update_trailer_url(self, value) -> None:
        self.trailer_url = value

    def update_metadata_source(self, value: str) -> None:
        self.metadata_source = value or "local"