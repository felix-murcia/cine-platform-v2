"""Identificar al usuario de un token de sesión."""

from src.shared.kernel.authentication import AuthenticationError
from src.user.domain.models import User
from src.user.domain.ports.out.repositories import IUserRepository
from src.user.domain.ports.out.services import IAuthService


class AuthenticateUseCase:
    def __init__(self, tokens: IAuthService, users: IUserRepository):
        self._tokens = tokens
        self._users = users

    def authenticate(self, token: str) -> User:
        payload = self._tokens.verify_token(token)
        if payload is None:
            raise AuthenticationError("Token invalido o expirado")
        user = self._users.find_by_id(str(payload.get("sub", "")))
        if user is None:
            raise AuthenticationError("Usuario no encontrado")
        if not user.is_active:
            raise AuthenticationError("Usuario inactivo")
        return user
