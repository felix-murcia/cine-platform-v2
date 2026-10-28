"""Tests TDD para caso de uso: crear comentario"""
import uuid

from src.comments.application.use_cases.create_comment import (
    CreateCommentPayload,
    CreateCommentUseCase,
)


class FakeCommentRepository:
    def __init__(self):
        self.saved = []

    def find_by_id(self, comment_id):  # noqa: ARG002
        return None

    def find_by_movie(self, movie_id, limit, offset):  # noqa: ARG002
        return []

    def count_by_movie(self, movie_id):  # noqa: ARG002
        return 0

    def save(self, comment):
        self.saved.append(comment)
        return comment

    def update(self, comment):  # noqa: ARG002
        return comment

    def delete(self, comment_id):  # noqa: ARG002
        return True


class TestCreateCommentUseCase:
    """Crear comentario"""

    def test_crea_comentario_valido(self):
        """RED: Un comentario válido se construye y persiste"""
        repo = FakeCommentRepository()
        use_case = CreateCommentUseCase(repo)
        payload = CreateCommentPayload(
            user_id=uuid.uuid4(),
            username="usuario",
            movie_id=uuid.uuid4(),
            movie_title="Película",
            comment_text="Buena película",
            is_spoiler=False,
        )

        result = use_case.execute(payload)

        assert result.comment_text == "Buena película"
        assert result.movie_id == payload.movie_id
        assert result.user_id == payload.user_id
        assert result.username == "usuario"
        assert result.movie_title == "Película"
        assert result.is_spoiler is False
        assert len(repo.saved) == 1
        assert repo.saved[0] is result

    def test_rechaza_comment_text_vacio(self):
        """RED: comment_text vacío debe rechazarse"""
        repo = FakeCommentRepository()
        use_case = CreateCommentUseCase(repo)
        payload = CreateCommentPayload(
            user_id=uuid.uuid4(),
            movie_id=uuid.uuid4(),
            comment_text="",
        )

        try:
            use_case.execute(payload)
            assert False, "Debe rechazar comment_text vacío"
        except ValueError:
            pass

        assert repo.saved == []

    def test_rechaza_comment_text_solo_espacios(self):
        """RED: comment_text con solo espacios debe rechazarse"""
        repo = FakeCommentRepository()
        use_case = CreateCommentUseCase(repo)
        payload = CreateCommentPayload(
            user_id=uuid.uuid4(),
            movie_id=uuid.uuid4(),
            comment_text="   ",
        )

        try:
            use_case.execute(payload)
            assert False, "Debe rechazar comment_text solo espacios"
        except ValueError:
            pass

        assert repo.saved == []

    def test_rechaza_movie_id_vacio(self):
        """RED: movie_id vacío debe rechazarse"""
        repo = FakeCommentRepository()
        use_case = CreateCommentUseCase(repo)
        payload = CreateCommentPayload(
            user_id=uuid.uuid4(),
            username="usuario",
            movie_id=None,
            comment_text="Texto",
        )

        try:
            use_case.execute(payload)
            assert False, "Debe rechazar movie_id vacío"
        except ValueError:
            pass

        assert repo.saved == []
