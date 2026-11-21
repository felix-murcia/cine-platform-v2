"""Tests para caso de uso: obtener comentario."""

import pytest
from src.comments.application.use_cases.get_comment import GetCommentUseCase
from src.comments.domain.models import Comment
from src.shared.exceptions import NotFoundException


class FakeCommentRepository:
    def __init__(self, existing=None):
        self._existing = existing

    def find_by_id(self, comment_id):
        return self._existing

    def find_by_movie(self, movie_id, limit, offset):
        return []

    def count_by_movie(self, movie_id):
        return 0

    def save(self, comment):
        return comment

    def update(self, comment):
        return comment

    def delete(self, comment_id):
        return True


def test_get_comment_returns_existing():
    existing = Comment(id="c1", comment_text="hola")
    uc = GetCommentUseCase(FakeCommentRepository(existing=existing))

    assert uc.execute("c1") is existing


def test_get_comment_raises_not_found():
    uc = GetCommentUseCase(FakeCommentRepository(existing=None))

    with pytest.raises(NotFoundException) as exc:
        uc.execute("missing")

    assert exc.value.entity == "Comment"
    assert exc.value.entity_id == "missing"
