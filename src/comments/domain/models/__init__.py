"""Modelos del dominio de comentarios"""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.shared.kernel.authentication import Principal
from src.shared.kernel.clock import utcnow


class NotCommentAuthorError(Exception):
    """El usuario no puede modificar un comentario ajeno."""


@dataclass
class Comment:
    """Comentario en contenido multimedia"""

    id: UUID = UUID(int=0)
    user_id: UUID = UUID(int=0)
    username: str = ""
    avatar_url: str | None = None
    movie_id: UUID = UUID(int=0)
    movie_title: str = ""
    tmdb_id: int | None = None
    comment_text: str = ""
    parent_comment_id: UUID | None = None
    is_spoiler: bool = False
    is_edited: bool = False
    likes_count: int = 0
    replies_count: int = 0
    is_reported: bool = False
    is_hidden: bool = False
    hidden_reason: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    can_edit: bool = False
    can_delete: bool = False
    replies: list["Comment"] | None = None

    def can_be_modified_by(self, actor: Principal) -> bool:
        """Solo el autor o un administrador."""
        if actor.is_admin() or "ROLE_ADMIN" in actor.roles:
            return True
        return str(self.user_id) == str(actor.id)

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_comment_text(self, value: str) -> None:
        self.comment_text = (value or "").strip()

    def update_is_spoiler(self, value: bool) -> None:
        self.is_spoiler = bool(value)
