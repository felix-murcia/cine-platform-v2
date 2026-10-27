"""Caso de uso US-001: Iniciar sesión OAuth2"""
from typing import Optional

from src.user.domain.ports.out.services import IOAuth2Client


class LoginOAuth2UseCase:
    """Caso de uso para iniciar sesión mediante OAuth2 (PKCE)."""

    def __init__(self, oauth2_client: IOAuth2Client):
        self._oauth2_client = oauth2_client

    def execute(self) -> Optional[str]:
        """Inicia el flujo OAuth2 PKCE; retorna URL de autorización."""
        code_verifier, code_challenge = self._oauth2_client.generate_pkce_pair()
        state = self._oauth2_client.generate_state()
        return self._oauth2_client.get_authorization_url(code_challenge, state)
