"""Caso de uso US-003: Cerrar sesión"""

from src.user.domain.ports.out.services import IOAuth2Client


class LogoutUseCase:
    """Invalida la sesión revocando el token en el proveedor OAuth2."""

    def __init__(self, oauth2_client: IOAuth2Client):
        self._oauth2_client = oauth2_client

    def execute(self, token: str) -> bool:
        """
        Revoca el token de acceso.

        Args:
            token: Token de acceso a revocar.

        Returns:
            True si la revocación tuvo éxito, False en caso contrario.
        """
        if not token:
            return False
        return self._oauth2_client.revoke_token(token)
