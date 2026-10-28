"""Caso de uso US-001: Iniciar sesión OAuth2"""
from typing import Optional, Dict


class LoginOAuth2UseCase:
    """Caso de uso para iniciar sesión mediante OAuth2 (PKCE)."""

    def __init__(self, oauth2_client):
        self._oauth2_client = oauth2_client

    def execute(self) -> Optional[Dict[str, str]]:
        """Inicia el flujo OAuth2 PKCE.

        Retorna la URL de autorización junto con el ``code_verifier`` y el
        ``state`` generados. El frontend debe persistir el ``code_verifier``
        (por ejemplo en sessionStorage) antes de redirigir al navegador hacia
        la ``authorization_url``, para poder intercambiar el ``code`` por un
        token al regresar del servidor OAuth2.
        """
        code_verifier, code_challenge = self._oauth2_client.generate_pkce_pair()
        state = self._oauth2_client.generate_state()
        authorization_url = self._oauth2_client.get_authorization_url(
            code_challenge, state
        )
        if not authorization_url:
            return None
        return {
            "authorization_url": authorization_url,
            "code_verifier": code_verifier,
            "state": state,
        }
