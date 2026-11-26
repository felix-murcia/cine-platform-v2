"""Renueva la sesión rotando el refresh token."""

from src.shared.exceptions import UnauthorizedException
from src.user.application.use_cases.session_tokens import (
    SessionTokens,
    sign_access_token,
)
from src.user.domain.ports.out.repositories import IUserRepository
from src.user.domain.ports.out.repositories.refresh_token import (
    IRefreshTokenRepository,
)
from src.user.domain.ports.out.services import IJWTService


class RefreshSessionUseCase:
    def __init__(
        self,
        users: IUserRepository,
        refresh_tokens: IRefreshTokenRepository,
        signer: IJWTService,
        refresh_ttl_days: int,
    ):
        self._users = users
        self._refresh_tokens = refresh_tokens
        self._signer = signer
        self._refresh_ttl_days = refresh_ttl_days

    def execute(self, refresh_token: str) -> SessionTokens | None:
        """None si el token no se puede rotar.

        No se lanza en ese caso: una excepción desharía la transacción y se
        perdería la revocación de la familia por reutilización.
        """
        rotation = self._refresh_tokens.rotate(refresh_token, self._refresh_ttl_days)
        if rotation is None:
            return None
        new_refresh_token, user_id = rotation
        user = self._users.find_by_id(user_id)
        if user is None or not user.is_active:
            raise UnauthorizedException("Usuario no valido o inactivo")
        return SessionTokens(
            access_token=sign_access_token(self._signer, user, list(user.roles)),
            refresh_token=new_refresh_token,
        )
