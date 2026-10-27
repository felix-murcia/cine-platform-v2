"""Caso de uso US-002: Mantener sesión válida"""
from typing import Dict, Optional

from src.user.domain.ports.out.services import IAuthService


class VerifyTokenUseCase:
    """Verifica un token de autenticación y recupera los datos del usuario."""

    def __init__(self, auth_service: IAuthService):
        self._auth_service = auth_service

    def execute(self, token: str) -> Optional[Dict]:
        """
        Verifica el token de autenticación.

        Args:
            token: Token JWT a verificar.

        Returns:
            Datos del usuario si el token es válido, None si no lo es.
        """
        return self._auth_service.verify_token(token)