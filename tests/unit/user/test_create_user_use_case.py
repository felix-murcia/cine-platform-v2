"""Tests TDD para crear usuario (CreateUserUseCase)."""
import pytest

from src.user.application.use_cases.create_user import CreateUserUseCase, CreateUserPayload
from src.user.domain.models import User, UserRole


class FakeUserWriter:
    """Repositorio de escritura en memoria para tests."""

    def __init__(self):
        self.saved = None

    def save(self, user: User) -> User:
        self.saved = user
        return user


class TestCreateUserUseCase:
    """CreateUserUseCase - crear usuario."""

    def setup_method(self):
        self.writer = FakeUserWriter()
        self.use_case = CreateUserUseCase(self.writer)

    def test_crea_usuario_valido_con_valores_por_defecto(self):
        """Debe crear el usuario con rol USER y activo por defecto."""
        payload = CreateUserPayload(email="ana@example.com", username="ana")
        user = self.use_case.execute(payload)

        assert isinstance(user, User)
        assert user.email == "ana@example.com"
        assert user.username == "ana"
        assert user.role == UserRole.USER
        assert user.is_active is True
        assert user.oauth_provider is None
        assert user.oauth_id is None
        assert user.avatar_url is None
        assert self.writer.saved is user

    def test_crea_usuario_con_todos_los_campos(self):
        """Debe construir la entidad con todos los campos del payload."""
        payload = CreateUserPayload(
            email="luis@example.com",
            username="luis",
            role="admin",
            is_active=False,
            oauth_provider="google",
            oauth_id="oauth-123",
            avatar_url="https://example.com/avatar.png",
        )
        user = self.use_case.execute(payload)

        assert user.role == UserRole.ADMIN
        assert user.is_active is False
        assert user.oauth_provider == "google"
        assert user.oauth_id == "oauth-123"
        assert user.avatar_url == "https://example.com/avatar.png"

    def test_rechaza_email_vacio(self):
        """No debe permitir crear usuario con email vacío."""
        payload = CreateUserPayload(email="", username="ana")
        with pytest.raises(ValueError, match="email"):
            self.use_case.execute(payload)

    def test_rechaza_username_vacio(self):
        """No debe permitir crear usuario con username vacío."""
        payload = CreateUserPayload(email="ana@example.com", username="  ")
        with pytest.raises(ValueError, match="username"):
            self.use_case.execute(payload)

    def test_rechaza_rol_invalido(self):
        """No debe permitir crear usuario con rol desconocido."""
        payload = CreateUserPayload(email="ana@example.com", username="ana", role="superadmin")
        with pytest.raises(ValueError):
            self.use_case.execute(payload)
