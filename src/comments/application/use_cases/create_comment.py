"""Caso de uso: crear comentario"""

from dataclasses import dataclass
from uuid import UUID

from src.comments.domain.models import Comment
from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.exceptions import ValidationException


@dataclass
class CreateCommentPayload:
    """Datos de entrada para crear un comentario."""

    user_id: UUID = UUID(int=0)
    username: str = ""
    avatar_url: str | None = None
    movie_id: UUID | None = None
    movie_title: str = ""
    tmdb_id: int | None = None
    comment_text: str = ""
    parent_comment_id: UUID | None = None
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
            raise ValidationException("comment_text no puede estar vacío")

        if payload_dto.movie_id is None:
            raise ValidationException("movie_id no puede estar vacío")

        self._check_parent(payload_dto)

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

    def _check_parent(self, payload_dto: CreateCommentPayload) -> None:
        if payload_dto.parent_comment_id is None:
            return
        parent = self._comment_repository.find_by_id(
            str(payload_dto.parent_comment_id)
        )
        if parent is None or str(parent.movie_id) != str(payload_dto.movie_id):
            raise ValidationException(
                "parent_comment_id no es un comentario de esta película"
            )
