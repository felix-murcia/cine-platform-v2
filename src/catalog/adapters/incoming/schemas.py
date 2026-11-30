"""Esquemas HTTP del contexto catalog."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MovieBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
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
    trailer_url: str | None = None


class MovieCreate(MovieBase):
    pass


class MovieUpdate(BaseModel):
    """Campos de catálogo editables de una película.

    Los campos de infraestructura (`path`, `filename`, `codec`, `resolution`,
    `is_optimized`, `optimized_profile`) los gestiona el sistema: cambiarlos
    por API puede romper el streaming de una película ya indexada (R-31).
    """

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(None, min_length=1, max_length=255)
    year: int | None = None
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
    metadata_source: str | None = None


class MovieOut(MovieBase):
    id: UUID | None = None
    has_poster: bool = False
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class MovieListItemOut(BaseModel):
    id: UUID | None = None
    title: str
    year: int | None = None
    genre: str | None = None
    has_poster: bool = False
    language: str | None = None
    created_at: datetime | None = None
    is_watched: bool = False
    progress_percent: int = 0

    class Config:
        from_attributes = True


class MovieListPage(BaseModel):
    items: list[MovieListItemOut]
    total: int
    limit: int
    offset: int


class MoviePage(BaseModel):
    items: list[MovieOut]
    total: int
    limit: int
    offset: int


class EpisodeBase(BaseModel):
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


class EpisodeOut(EpisodeBase):
    id: UUID | None = None
    serie_id: UUID | None = None

    class Config:
        from_attributes = True


class SerieBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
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
    trailer_url: str | None = None


class SerieCreate(SerieBase):
    episodes: list[EpisodeBase] = []


class SerieUpdate(SerieBase):
    name: str | None = None  # type: ignore[assignment]


class SerieOut(SerieBase):
    id: UUID | None = None
    created_at: datetime | None = None
    episodes: list[EpisodeOut] = []
    is_watched: bool = False

    class Config:
        from_attributes = True


class SeriePage(BaseModel):
    items: list[SerieOut]
    total: int
    limit: int
    offset: int
