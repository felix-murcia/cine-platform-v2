"""Caso de uso: crear usuario"""

from dataclasses import dataclass

from src.shared.exceptions import ValidationException
from src.user.domain.models import User, UserRole
from src.user.domain.ports.out.repositories import IUserWriter


@dataclass(frozen=True)
class CreateUserPayload:
    """Datos de entrada para crear un usuario."""

    email: str
    username: str
    role: str = "user"
    is_active: bool = True
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None


class CreateUserUseCase:
    """Crea un nuevo usuario en el sistema."""

    def __init__(self, user_writer: IUserWriter):
        self._user_writer = user_writer

    def execute(self, payload: CreateUserPayload) -> User:
        """Crea y persiste un usuario.

        Args:
            payload: Datos del usuario a crear.

        Returns:
            Usuario creado.

        Raises:
            ValueError: si email o username están vacíos, o el rol es inválido.
        """
        email = (payload.email or "").strip()
        username = (payload.username or "").strip()
        if not email:
            raise ValidationException("email no puede estar vacío")
        if not username:
            raise ValidationException("username no puede estar vacío")

        user = User(
            email=email,
            username=username,
            role=UserRole(payload.role),
            is_active=payload.is_active,
            oauth_provider=payload.oauth_provider,
            oauth_id=payload.oauth_id,
            avatar_url=payload.avatar_url,
        )
        return self._user_writer.save(user)
