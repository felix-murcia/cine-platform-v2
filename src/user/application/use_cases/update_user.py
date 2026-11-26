"""Caso de uso: actualizar usuario"""

from pydantic import BaseModel
from src.shared.exceptions import NotFoundException, ValidationException
from src.user.domain.models import User
from src.user.domain.ports.out.repositories import IUserRepository, IUserWriter


class UpdateUserPayload(BaseModel):
    """Datos de entrada para actualizar un usuario (todos opcionales)."""

    email: str | None = None
    username: str | None = None
    role: str | None = None
    is_active: bool | None = None
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None


class UpdateUserUseCase:
    """Actualiza los datos de un usuario existente."""

    def __init__(self, user_reader: IUserRepository, user_writer: IUserWriter):
        self._user_reader = user_reader
        self._user_writer = user_writer

    def execute(self, user_id: str, payload: UpdateUserPayload) -> User:
        """Actualiza los campos enviados de un usuario.

        Args:
            user_id: Identificador del usuario a actualizar.
            payload: Campos a actualizar (solo los enviados se aplican).

        Returns:
            Usuario actualizado.

        Raises:
            ValueError: si user_id está vacío.
            NotFoundException: si el usuario no existe.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        user = self._user_reader.find_by_id(user_id)
        if user is None:
            raise NotFoundException("User", user_id)

        data = payload.model_dump(exclude_unset=True)
        for field, value in data.items():
            if value is None:
                continue
            setter = getattr(user, f"update_{field}", None)
            if setter is None:
                raise ValidationException(f"Campo no actualizable: {field}")
            setter(value)

        return self._user_writer.update(user)
