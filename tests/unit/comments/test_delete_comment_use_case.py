"""Tests para caso de uso: eliminar comentario."""

from unittest.mock import Mock

import pytest
from src.comments.application.use_cases.delete_comment import DeleteCommentUseCase
from src.comments.domain.models import Comment
from src.shared.exceptions import NotFoundException

ADMIN = Mock(roles=["ROLE_ADMIN"])


class FakeCommentRepository:
    def __init__(self, deleted=True):
        self._deleted = deleted
        self.deleted_ids = []

    def find_by_id(self, comment_id):
        return Comment() if self._deleted else None

    def find_by_movie(self, movie_id, limit, offset):
        return []

    def count_by_movie(self, movie_id):
        return 0

    def save(self, comment):
        return comment

    def update(self, comment):
        return comment

    def delete(self, comment_id):
        self.deleted_ids.append(comment_id)
        return self._deleted


def test_delete_comment_deletes_existing():
    repo = FakeCommentRepository(deleted=True)
    uc = DeleteCommentUseCase(repo)

    uc.execute("c1", ADMIN)

    assert repo.deleted_ids == ["c1"]


def test_delete_comment_raises_not_found():
    uc = DeleteCommentUseCase(FakeCommentRepository(deleted=False))

    with pytest.raises(NotFoundException) as exc:
        uc.execute("missing", ADMIN)

    assert exc.value.entity == "Comment"
