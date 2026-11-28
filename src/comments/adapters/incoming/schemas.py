"""Esquemas HTTP del contexto comments."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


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

    user_id: str | None = None  # type: ignore[assignment]
    username: str | None = None  # type: ignore[assignment]


class CommentUpdate(BaseModel):
    """Entrada de edición: solo lo que el autor puede cambiar."""

    comment_text: str = Field(..., min_length=1)
    is_spoiler: bool = False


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
