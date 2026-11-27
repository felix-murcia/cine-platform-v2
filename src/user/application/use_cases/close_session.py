"""Cierra la sesión: revoca el refresh propio y el token del proveedor."""

import hashlib
import logging

from src.user.domain.ports.out.repositories.refresh_token import (
    IRefreshTokenRepository,
)
from src.user.domain.ports.out.services import IOAuth2Client

logger = logging.getLogger(__name__)


class CloseSessionUseCase:
    def __init__(
        self, refresh_tokens: IRefreshTokenRepository, oauth2_client: IOAuth2Client
    ):
        self._refresh_tokens = refresh_tokens
        self._oauth2_client = oauth2_client

    def execute(self, refresh_token: str | None, provider_token: str | None) -> None:
        if refresh_token:
            token_hash = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
            self._refresh_tokens.mark_revoked(token_hash)
        # Si el proveedor falla, la sesión local se cierra igualmente.
        if provider_token and not self._oauth2_client.revoke_token(provider_token):
            logger.warning("No se pudo revocar: el token del proveedor sigue vigente")
