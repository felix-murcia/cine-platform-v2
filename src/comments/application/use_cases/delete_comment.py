"""Caso de uso: eliminar comentario."""

from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.exceptions import NotFoundException


class DeleteCommentUseCase:
    """Elimina un comentario existente."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(self, comment_id: str) -> None:
        deleted = self._comment_repository.delete(comment_id)
        if not deleted:
            raise NotFoundException("Comment", comment_id)
