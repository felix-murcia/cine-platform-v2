"""Tests para caso de uso: listar comentarios de película."""

from src.comments.application.use_cases.list_movie_comments import (
    ListMovieCommentsUseCase,
)
from src.comments.domain.models import Comment


class FakeCommentRepository:
    def __init__(self, items=None, total=0):
        self._items = items or []
        self._total = total
        self.calls = []

    def find_by_id(self, comment_id):
        return None

    def find_by_movie(self, movie_id, limit, offset):
        self.calls.append((movie_id, limit, offset))
        return self._items

    def count_by_movie(self, movie_id):
        return self._total

    def save(self, comment):
        return comment

    def update(self, comment):
        return comment

    def delete(self, comment_id):
        return True


def test_list_movie_comments_returns_items_and_total():
    items = [Comment(id="c1", movie_id="m1", comment_text="hola")]
    repo = FakeCommentRepository(items=items, total=7)
    uc = ListMovieCommentsUseCase(repo)

    result = uc.execute("m1", limit=20, offset=0)

    assert result.items == items
    assert result.total == 7
    assert repo.calls == [("m1", 20, 0)]
