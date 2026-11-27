"""DTOs Pydantic para la API REST v1 - Cine Platform V2"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# ---------- Catalog: Movie ----------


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


# ---------- Catalog: Serie / Episode ----------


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
    name: str | None = None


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


# ---------- User ----------


class UserBase(BaseModel):
    email: str = Field(..., min_length=1)
    username: str = Field(..., min_length=1, max_length=100)
    role: str = "user"
    is_active: bool = True
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None


class UserCreate(UserBase):
    pass


class UserUpdate(UserBase):
    email: str | None = None
    username: str | None = None


class UserOut(UserBase):
    id: UUID | None = None
    created_at: datetime | None = None
    last_login: datetime | None = None

    class Config:
        from_attributes = True


class ProfileOut(BaseModel):
    """Perfil propio, con los roles que el frontend usa para autorizar."""

    # str además de UUID: un id antiguo no debe impedir leer el propio perfil.
    id: UUID | str | None = None
    email: str
    username: str
    role: str
    roles: list[str] = Field(default_factory=list)
    is_active: bool
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None
    created_at: datetime | None = None
    last_login: datetime | None = None

    class Config:
        from_attributes = True


class UserPage(BaseModel):
    items: list[UserOut]
    total: int


# ---------- Player: Progress ----------


class ProgressBase(BaseModel):
    user_id: str
    media_type: str = "movie"
    media_id: str
    position: int = 0
    duration: int = 0
    is_completed: bool = False
    watch_count: int = 0


class ProgressCreate(BaseModel):
    """Entrada de progreso: user_id se toma de la sesión, no del cliente.

    user_id es opcional solo para detectar envío indebido (-> 400).
    """

    media_type: str = "movie"
    media_id: str
    position: int = 0
    duration: int = 0
    is_completed: bool = False
    watch_count: int = 0
    user_id: str | None = None


class ProgressOut(ProgressBase):
    id: UUID | None = None

    class Config:
        from_attributes = True


# ---------- Watchlist: WatchHistory / Favorite ----------


class WatchHistoryBase(BaseModel):
    user_id: str
    media_type: str = "movie"
    media_id: str
    duration_watched: int = 0


class WatchHistoryOut(WatchHistoryBase):
    id: UUID | None = None
    watch_date: datetime | None = None

    class Config:
        from_attributes = True


class FavoriteBase(BaseModel):
    user_id: str
    media_type: str = "movie"
    media_id: str


class FavoriteOut(FavoriteBase):
    id: UUID | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class FavoriteToggle(BaseModel):
    media_type: str = "movie"
    media_id: str


# ---------- Comments ----------


class CommentBase(BaseModel):
    user_id: str
    username: str = ""
    movie_id: str
    movie_title: str = ""
    tmdb_id: int | None = None
    comment_text: str = Field(..., min_length=1)
    parent_comment_id: str | None = None
    is_spoiler: bool = False


class CommentCreate(CommentBase):
    """Entrada de comentario: user_id se toma de la sesión, no del cliente.

    user_id es opcional solo para detectar envío indebido (-> 400).
    username se ignora; se toma del perfil de la sesión.
    """

    user_id: str | None = None
    username: str | None = None


class CommentOut(CommentBase):
    id: UUID | None = None
    avatar_url: str | None = None
    is_edited: bool = False
    likes_count: int = 0
    is_reported: bool = False
    is_hidden: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class CommentPage(BaseModel):
    items: list[CommentOut]
    total: int
    limit: int
    offset: int


# ---------- Optimizer ----------


class OptimizationJobBase(BaseModel):
    movie_id: str
    status: str = "queued"
    profile: str = ""


class OptimizationJobCreate(OptimizationJobBase):
    pass


class OptimizationJobOut(OptimizationJobBase):
    id: UUID | None = None
    filename: str | None = None
    progress: float = 0.0
    input_path: str | None = None
    output_path: str | None = None
    result_file_path: str | None = None
    error_message: str | None = None
    eta: int | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    category: str | None = None
    torrent_id: str | None = None

    class Config:
        from_attributes = True


# ---------- Auth ----------


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AuthURLResponse(BaseModel):
    authorization_url: str
    state: str


# ---------- Player: Stream ----------


class StreamProgressOut(BaseModel):
    position: int = 0
    duration: int = 0
    is_completed: bool = False
    can_resume: bool = False


class StreamSourceOut(BaseModel):
    stream_url: str
    movie_id: str
    title: str
    poster: str | None = None
    progress: StreamProgressOut | None = None
    expires_at: str | None = None  # ISO 8601 UTC (ADR-018, emision de stream)

    class Config:
        from_attributes = True


# ---------- Cast ----------

NonEmpty = Annotated[str, Field(min_length=1)]


class DlnaPlayRequest(BaseModel):
    av_control_url: NonEmpty
    stream_url: NonEmpty
    title: str = "Película"


class ChromecastPlayRequest(BaseModel):
    host: NonEmpty
    port: int = 8009
    stream_url: NonEmpty
    title: str = "Película"


# ---------- Propuestas ----------


class PropuestaCreate(BaseModel):
    titulos: list[str]


class PropuestaUpdate(BaseModel):
    estado: str | None = None
    notas_admin: str | None = None
