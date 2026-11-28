"""Caso de uso: eliminar comentario."""

from src.comments.domain.models import NotCommentAuthorError
from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.exceptions import NotFoundException
from src.shared.kernel.authentication import Principal


class DeleteCommentUseCase:
    """Elimina un comentario existente."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(self, comment_id: str, actor: Principal) -> None:
        comment = self._comment_repository.find_by_id(comment_id)
        if comment is None:
            raise NotFoundException("Comment", comment_id)
        if not comment.can_be_modified_by(actor):
            raise NotCommentAuthorError(comment_id)
        deleted = self._comment_repository.delete(comment_id)
        if not deleted:
            raise NotFoundException("Comment", comment_id)
