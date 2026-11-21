"""Caso de uso: listar comentarios de una película."""

from dataclasses import dataclass

from src.comments.domain.models import Comment
from src.comments.domain.ports.out.repositories import ICommentRepository


@dataclass(frozen=True)
class ListMovieCommentsResult:
    items: list[Comment]
    total: int


class ListMovieCommentsUseCase:
    """Lista comentarios paginados de una película."""

    def __init__(self, comment_repository: ICommentRepository):
        self._comment_repository = comment_repository

    def execute(
        self, movie_id: str, limit: int, offset: int
    ) -> ListMovieCommentsResult:
        items = self._comment_repository.find_by_movie(
            movie_id, limit=limit, offset=offset
        )
        total = self._comment_repository.count_by_movie(movie_id)
        return ListMovieCommentsResult(items=items, total=total)
