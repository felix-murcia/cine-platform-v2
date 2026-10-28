"""Caso de uso: crear comentario"""
from dataclasses import dataclass
from typing import Optional
from uuid import UUID

from src.comments.domain.models import Comment
from src.comments.domain.ports.out.repositories import ICommentRepository


@dataclass
class CreateCommentPayload:
    """Datos de entrada para crear un comentario."""
    user_id: UUID = UUID(int=0)
    username: str = ""
    avatar_url: Optional[str] = None
    movie_id: Optional[UUID] = None
    movie_title: str = ""
    tmdb_id: Optional[int] = None
    comment_text: str = ""
    parent_comment_id: Optional[UUID] = None
    is_spoiler: bool = False


class CreateCommentUseCase:
    """Crea un comentario validando los campos de entrada."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(self, payload_dto: CreateCommentPayload) -> Comment:
        """
        Crea y persiste un comentario.

        Args:
            payload_dto: Datos del comentario a crear.

        Returns:
            Comentario creado y persistido.

        Raises:
            ValueError: si comment_text o movie_id están vacíos.
        """
        comment_text = (payload_dto.comment_text or "").strip()
        if not comment_text:
            raise ValueError("comment_text no puede estar vacío")

        if payload_dto.movie_id is None:
            raise ValueError("movie_id no puede estar vacío")

        comment = Comment(
            user_id=payload_dto.user_id,
            username=payload_dto.username,
            avatar_url=payload_dto.avatar_url,
            movie_id=payload_dto.movie_id,
            movie_title=payload_dto.movie_title,
            tmdb_id=payload_dto.tmdb_id,
            comment_text=comment_text,
            parent_comment_id=payload_dto.parent_comment_id,
            is_spoiler=payload_dto.is_spoiler,
        )
        return self._comment_repository.save(comment)
