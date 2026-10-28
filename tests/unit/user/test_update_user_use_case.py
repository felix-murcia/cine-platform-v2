"""Tests TDD para actualizar usuario (UpdateUserUseCase)."""
from uuid import uuid4

import pytest

from src.user.application.use_cases.update_user import UpdateUserUseCase, UpdateUserPayload
from src.user.domain.models import User, UserRole
from src.shared.exceptions import NotFoundException


class FakeUserRepository:
    """Repositorio de lectura en memoria para tests."""

    def __init__(self, user: User | None = None):
        self._user = user
        self.last_id = None

    def find_by_email(self, email: str):
        return None

    def find_by_id(self, user_id: str):
        self.last_id = user_id
        return self._user

    def find_by_oauth(self, provider: str, oauth_id: str):
        return None

    def list_paginated(self, limit: int, offset: int):
        return [], 0


class FakeUserWriter:
    """Repositorio de escritura en memoria para tests."""

    def __init__(self):
        self.updated = None

    def save(self, user: User) -> User:
        return user

    def update(self, user: User) -> User:
        self.updated = user
        return user


class TestUpdateUserUseCase:
    """UpdateUserUseCase - actualizar usuario existente."""

    def setup_method(self):
        self.existing = User(
            id=uuid4(),
            email="ana@example.com",
            username="ana",
            role=UserRole.USER,
            is_active=True,
        )
        self.repository = FakeUserRepository(self.existing)
        self.writer = FakeUserWriter()
        self.use_case = UpdateUserUseCase(self.repository, self.writer)

    def test_actualiza_campos_del_payload(self):
        """Debe aplicar solo los campos enviados y persistir el usuario."""
        payload = UpdateUserPayload(email="ana.nueva@example.com", username="ana2")
        user = self.use_case.execute(str(self.existing.id), payload)

        assert user.email == "ana.nueva@example.com"
        assert user.username == "ana2"
        assert user.role == UserRole.USER  # no enviado, se mantiene
        assert user.is_active is True  # no enviado, se mantiene
        assert self.writer.updated is user
        assert self.repository.last_id == str(self.existing.id)

    def test_actualiza_rol_conversion(self):
        """El campo role se convierte a UserRole antes de asignar."""
        payload = UpdateUserPayload(role="admin")
        user = self.use_case.execute(str(self.existing.id), payload)

        assert user.role == UserRole.ADMIN
        assert isinstance(user.role, UserRole)

    def test_actualiza_todos_los_campos_opcionales(self):
        """Debe aplicar email, username, is_active y campos OAuth."""
        payload = UpdateUserPayload(
            email="luis@example.com",
            username="luis",
            is_active=False,
            oauth_provider="google",
            oauth_id="oauth-999",
            avatar_url="https://example.com/a.png",
        )
        user = self.use_case.execute(str(self.existing.id), payload)

        assert user.email == "luis@example.com"
        assert user.username == "luis"
        assert user.is_active is False
        assert user.oauth_provider == "google"
        assert user.oauth_id == "oauth-999"
        assert user.avatar_url == "https://example.com/a.png"

    def test_lanza_notfound_when_usuario_no_existe(self):
        """Debe lanzar NotFoundException si el usuario no existe."""
        self.repository._user = None
        payload = UpdateUserPayload(email="nadie@example.com")

        with pytest.raises(NotFoundException) as exc:
            self.use_case.execute("uuid-inexistente", payload)

        assert exc.value.entity == "User"
        assert exc.value.entity_id == "uuid-inexistente"
        assert self.writer.updated is None

    def test_rechaza_user_id_vacio(self):
        """No debe actualizar con user_id vacío."""
        payload = UpdateUserPayload(email="ana@example.com")
        with pytest.raises(ValueError, match="user_id"):
            self.use_case.execute("", payload)
