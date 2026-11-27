"""Esquemas HTTP del contexto watchlist."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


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
