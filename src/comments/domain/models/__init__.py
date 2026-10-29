"""Modelos del dominio de comentarios"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from uuid import UUID


@dataclass
class Comment:
    """Comentario en contenido multimedia"""
    id: UUID = UUID(int=0)
    user_id: UUID = UUID(int=0)
    username: str = ""
    avatar_url: Optional[str] = None
    movie_id: UUID = UUID(int=0)
    movie_title: str = ""
    tmdb_id: Optional[int] = None
    comment_text: str = ""
    parent_comment_id: Optional[UUID] = None
    is_spoiler: bool = False
    is_edited: bool = False
    likes_count: int = 0
    replies_count: int = 0
    is_reported: bool = False
    is_hidden: bool = False
    hidden_reason: Optional[str] = None
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
    can_edit: bool = False
    can_delete: bool = False
    replies: Optional[List['Comment']] = None

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_comment_text(self, value: str) -> None:
        self.comment_text = (value or "").strip()

    def update_is_spoiler(self, value: bool) -> None:
        self.is_spoiler = bool(value)