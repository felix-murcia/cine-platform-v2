"""Esquemas HTTP del contexto optimizer."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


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
