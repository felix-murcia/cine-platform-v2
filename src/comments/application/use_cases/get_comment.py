"""Caso de uso: obtener comentario por id."""

from src.comments.domain.models import Comment
from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.exceptions import NotFoundException


class GetCommentUseCase:
    """Obtiene un comentario existente."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(self, comment_id: str) -> Comment:
        comment = self._comment_repository.find_by_id(comment_id)
        if comment is None:
            raise NotFoundException("Comment", comment_id)
        return comment
