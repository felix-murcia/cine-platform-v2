"""Esquemas HTTP del contexto player."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field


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


class DlnaStopRequest(BaseModel):
    av_control_url: NonEmpty


class ChromecastStopRequest(BaseModel):
    host: NonEmpty
    port: int = 8009
