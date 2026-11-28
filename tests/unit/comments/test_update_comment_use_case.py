"""Tests TDD para caso de uso: actualizar comentario"""
import uuid
from unittest.mock import Mock

from src.comments.application.use_cases.update_comment import (
    UpdateCommentPayload,
    UpdateCommentUseCase,
)
from src.comments.domain.models import Comment
from src.shared.exceptions import NotFoundException

ADMIN = Mock(roles=["ROLE_ADMIN"])


class FakeCommentRepository:
    def __init__(self, existing=None):
        self._existing = existing
        self.updated = None

    def find_by_id(self, comment_id):  # noqa: ARG002
        return self._existing

    def find_by_movie(self, movie_id, limit, offset):  # noqa: ARG002
        return []

    def count_by_movie(self, movie_id):  # noqa: ARG002
        return 0

    def save(self, comment):  # noqa: ARG002
        return comment

    def update(self, comment):
        self.updated = comment
        return comment

    def delete(self, comment_id):  # noqa: ARG002
        return True


class TestUpdateCommentUseCase:
    """Actualizar comentario"""

    def test_actualiza_comentario_existente(self):
        """RED: Comentario existente se actualiza y devuelve"""
        existing = Comment(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            username="usuario",
            movie_id=uuid.uuid4(),
            movie_title="Película",
            comment_text="Texto original",
            is_spoiler=False,
        )
        repo = FakeCommentRepository(existing=existing)
        use_case = UpdateCommentUseCase(repo)
        payload = UpdateCommentPayload(comment_text="Texto actualizado", is_spoiler=True)

        result = use_case.execute(str(existing.id), payload, ADMIN)

        assert result is existing
        assert result.comment_text == "Texto actualizado"
        assert result.is_spoiler is True
        assert repo.updated is existing

    def test_lanza_not_found_si_no_existe(self):
        """RED: Comentario inexistente lanza NotFoundException"""
        repo = FakeCommentRepository(existing=None)
        use_case = UpdateCommentUseCase(repo)
        payload = UpdateCommentPayload(comment_text="Nuevo", is_spoiler=False)

        try:
            use_case.execute("comment-inexistente", payload, ADMIN)
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException as exc:
            assert exc.entity == "Comment"
            assert exc.entity_id == "comment-inexistente"

        assert repo.updated is None

    def test_rechaza_comment_id_vacio(self):
        """RED: comment_id vacío debe rechazarse"""
        repo = FakeCommentRepository(existing=None)
        use_case = UpdateCommentUseCase(repo)
        payload = UpdateCommentPayload(comment_text="Nuevo", is_spoiler=False)

        try:
            use_case.execute("", payload, ADMIN)
            assert False, "Debe rechazar comment_id vacío"
        except ValueError:
            pass

        assert repo.updated is None
