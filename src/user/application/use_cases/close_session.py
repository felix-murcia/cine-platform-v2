"""Revoca el refresh token de la sesión del navegador."""

import hashlib

from src.user.domain.ports.out.repositories.refresh_token import (
    IRefreshTokenRepository,
)


class CloseSessionUseCase:
    def __init__(self, refresh_tokens: IRefreshTokenRepository):
        self._refresh_tokens = refresh_tokens

    def execute(self, refresh_token: str) -> None:
        token_hash = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
        self._refresh_tokens.mark_revoked(token_hash)
