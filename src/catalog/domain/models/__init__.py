"""Modelos del dominio del catálogo"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class PosterImage:
    """Imagen de póster incrustada, lista para servir."""

    content: bytes
    mime: str


@dataclass(frozen=True)
class CatalogEntryRef:
    """Identifica una entrada del catálogo y su ruta, sin cargar el resto."""

    id: str
    title: str
    path: str


@dataclass
class Movie:
    """Entidad que representa una película en el catálogo"""

    id: UUID | None = None
    title: str = ""
    year: int | None = None
    path: str = ""
    filename: str = ""
    thumbnail: str | None = None
    duration: int | None = None
    size: int | None = None
    imdb_id: str | None = None
    plot: str | None = None
    genre: str | None = None
    director: str | None = None
    actors: str | None = None
    poster: str | None = None
    imdb_rating: float | None = None
    runtime: int | None = None
    language: str | None = None
    country: str | None = None
    awards: str | None = None
    box_office: str | None = None
    production: str | None = None
    codec: str | None = None
    resolution: str | None = None
    is_optimized: bool = False
    optimized_profile: str | None = None
    metadata_source: str = "local"
    created_at: datetime | None = None
    trailer_url: str | None = None
    # True cuando hay póster incrustado y el listado no lo ha cargado.
    poster_omitted: bool = False

    @property
    def has_poster(self) -> bool:
        return self.poster_omitted or bool(self.poster)

    # Metadatos alineados con el legacy (tabla catalog)
    rated: str | None = None
    released: str | None = None
    writer: str | None = None
    plot_es: str | None = None
    metascore: int | None = None
    imdb_votes: str | None = None
    original_title: str | None = None
    budget: str | None = None
    tagline: str | None = None
    popularity_rank: int | None = None
    opening_weekend: str | None = None
    quality: str | None = None
    notes: str | None = None
    omdb_enriched: bool = False
    ratings: Any | None = None
    keywords: Any | None = None
    filming_locations: Any | None = None
    full_response: Any | None = None
    hero_image: bytes | None = None

    def title_clean(self) -> str:
        import re

        title = self.title
        title = re.sub(r"\s*\(\d{4}\)\s*", "", title)
        title = title.replace("-optimized", "").strip()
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

    def update_rated(self, value) -> None:
        self.rated = value

    def update_released(self, value) -> None:
        self.released = value

    def update_writer(self, value) -> None:
        self.writer = value

    def update_plot_es(self, value) -> None:
        self.plot_es = value

    def update_metascore(self, value) -> None:
        self.metascore = int(value) if value is not None else None

    def update_imdb_votes(self, value) -> None:
        self.imdb_votes = value

    def update_original_title(self, value) -> None:
        self.original_title = value

    def update_budget(self, value) -> None:
        self.budget = value

    def update_tagline(self, value) -> None:
        self.tagline = value

    def update_popularity_rank(self, value) -> None:
        self.popularity_rank = int(value) if value is not None else None

    def update_opening_weekend(self, value) -> None:
        self.opening_weekend = value

    def update_quality(self, value) -> None:
        self.quality = value

    def update_notes(self, value) -> None:
        self.notes = value

    def update_omdb_enriched(self, value: bool) -> None:
        self.omdb_enriched = bool(value)

    def update_ratings(self, value) -> None:
        self.ratings = value

    def update_keywords(self, value) -> None:
        self.keywords = value

    def update_filming_locations(self, value) -> None:
        self.filming_locations = value

    def update_full_response(self, value) -> None:
        self.full_response = value

    def update_hero_image(self, value) -> None:
        self.hero_image = value


@dataclass
class Episode:
    """Entidad que representa un episodio de una serie"""

    id: UUID | None = None
    serie_id: UUID | None = None
    season: int = 1
    episode_number: int = 1
    title: str = ""
    path: str = ""
    filename: str = ""
    thumbnail: str | None = None
    duration: int | None = None
    size: int | None = None
    imdb_id: str | None = None
    plot: str | None = None
    aired_date: str | None = None
    codec: str | None = None
    resolution: str | None = None
    is_optimized: bool = False

    def display_title(self) -> str:
        return f"S{self.season:02d}E{self.episode_number:02d} - {self.title}"


@dataclass
class Serie:
    """Entidad que representa una serie de TV"""

    id: UUID | None = None
    name: str = ""
    year_start: int | None = None
    year_end: int | None = None
    path: str = ""
    thumbnail: str | None = None
    imdb_id: str | None = None
    plot: str | None = None
    genre: str | None = None
    creator: str | None = None
    actors: str | None = None
    poster: str | None = None
    imdb_rating: float | None = None
    total_seasons: int | None = None
    created_at: datetime | None = None
    episodes: list[Episode] = field(default_factory=list)
    trailer_url: str | None = None
    metadata_source: str = "local"

    # Metadatos alineados con el legacy (tabla catalog)
    director: str | None = None
    runtime: int | None = None
    country: str | None = None
    language: str | None = None
    awards: str | None = None
    box_office: str | None = None
    rated: str | None = None
    released: str | None = None
    writer: str | None = None
    plot_es: str | None = None
    metascore: int | None = None
    imdb_votes: str | None = None
    original_title: str | None = None
    budget: str | None = None
    tagline: str | None = None
    popularity_rank: int | None = None
    opening_weekend: str | None = None
    quality: str | None = None
    notes: str | None = None
    omdb_enriched: bool = False
    ratings: Any | None = None
    keywords: Any | None = None
    filming_locations: Any | None = None
    full_response: Any | None = None
    hero_image: bytes | None = None

    def display_title(self) -> str:
        if self.year_start:
            if self.year_end and self.year_end != self.year_start:
                return f"{self.name} ({self.year_start}-{self.year_end})"
            return f"{self.name} ({self.year_start})"
        return self.name

    def get_episodes_by_season(self, season: int) -> list[Episode]:
        return sorted(
            [ep for ep in self.episodes if ep.season == season],
            key=lambda e: e.episode_number,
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

    def update_director(self, value) -> None:
        self.director = value

    def update_runtime(self, value) -> None:
        self.runtime = int(value) if value is not None else None

    def update_country(self, value) -> None:
        self.country = value

    def update_language(self, value) -> None:
        self.language = value

    def update_awards(self, value) -> None:
        self.awards = value

    def update_box_office(self, value) -> None:
        self.box_office = value

    def update_rated(self, value) -> None:
        self.rated = value

    def update_released(self, value) -> None:
        self.released = value

    def update_writer(self, value) -> None:
        self.writer = value

    def update_plot_es(self, value) -> None:
        self.plot_es = value

    def update_metascore(self, value) -> None:
        self.metascore = int(value) if value is not None else None

    def update_imdb_votes(self, value) -> None:
        self.imdb_votes = value

    def update_original_title(self, value) -> None:
        self.original_title = value

    def update_budget(self, value) -> None:
        self.budget = value

    def update_tagline(self, value) -> None:
        self.tagline = value

    def update_popularity_rank(self, value) -> None:
        self.popularity_rank = int(value) if value is not None else None

    def update_opening_weekend(self, value) -> None:
        self.opening_weekend = value

    def update_quality(self, value) -> None:
        self.quality = value

    def update_notes(self, value) -> None:
        self.notes = value

    def update_omdb_enriched(self, value: bool) -> None:
        self.omdb_enriched = bool(value)

    def update_ratings(self, value) -> None:
        self.ratings = value

    def update_keywords(self, value) -> None:
        self.keywords = value

    def update_filming_locations(self, value) -> None:
        self.filming_locations = value

    def update_full_response(self, value) -> None:
        self.full_response = value

    def update_hero_image(self, value) -> None:
        self.hero_image = value
