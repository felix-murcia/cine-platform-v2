"""Usuario autenticado, visto por los contextos que no son `user`."""

from typing import Protocol
from uuid import UUID


class Principal(Protocol):
    id: UUID | None
    username: str
    avatar_url: str | None
    roles: list[str]

    def is_admin(self) -> bool: ...


class AuthenticationError(Exception):
    """El token no identifica a un usuario que pueda entrar."""


class IAuthenticator(Protocol):
    def authenticate(self, token: str) -> Principal:
        """Devuelve el usuario del token o lanza AuthenticationError."""
