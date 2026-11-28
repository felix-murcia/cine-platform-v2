"""Caso de uso: actualizar comentario"""

from dataclasses import dataclass

from src.comments.domain.models import Comment, NotCommentAuthorError
from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.exceptions import NotFoundException, ValidationException
from src.shared.kernel.authentication import Principal


@dataclass
class UpdateCommentPayload:
    """Datos de entrada para actualizar un comentario."""

    comment_text: str = ""
    is_spoiler: bool = False


class UpdateCommentUseCase:
    """Actualiza un comentario existente."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(
        self, comment_id: str, payload_dto: UpdateCommentPayload, actor: Principal
    ) -> Comment:
        """
        Actualiza comment_text e is_spoiler de un comentario existente.

        Args:
            comment_id: Identificador del comentario.
            payload_dto: Campos a actualizar.
            actor: Usuario que pide el cambio.

        Returns:
            Comentario actualizado.

        Raises:
            ValueError: si comment_id está vacío.
            NotFoundException: si el comentario no existe.
            NotCommentAuthorError: si no es el autor ni administrador.
        """
        if not (comment_id or "").strip():
            raise ValidationException("comment_id no puede estar vacío")

        comment = self._comment_repository.find_by_id(comment_id)
        if comment is None:
            raise NotFoundException("Comment", comment_id)

        if not comment.can_be_modified_by(actor):
            raise NotCommentAuthorError(comment_id)

        comment.update_comment_text(payload_dto.comment_text)
        comment.update_is_spoiler(payload_dto.is_spoiler)

        return self._comment_repository.update(comment)
