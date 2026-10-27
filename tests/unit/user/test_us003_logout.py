"""Tests TDD para US-003: Cerrar sesión"""
from unittest.mock import Mock

from src.user.application.use_cases.logout import LogoutUseCase
from src.user.domain.ports.out.services import IOAuth2Client


class TestUS003Logout:
    """US-003 - Cerrar sesión"""

    def test_logout_revokes_token(self):
        """RED: El logout debe revocar el token en el proveedor OAuth2"""
        mock_client = Mock(spec=IOAuth2Client)
        mock_client.revoke_token.return_value = True

        use_case = LogoutUseCase(mock_client)
        result = use_case.execute("access-token")

        assert result is True
        mock_client.revoke_token.assert_called_once_with("access-token")

    def test_logout_returns_false_when_revocation_fails(self):
        """RED: Debe informar si la revocación no tuvo éxito"""
        mock_client = Mock(spec=IOAuth2Client)
        mock_client.revoke_token.return_value = False

        use_case = LogoutUseCase(mock_client)
        result = use_case.execute("access-token")

        assert result is False

    def test_logout_rejects_empty_token(self):
        """RED: Sin credenciales no hay nada que revocar"""
        mock_client = Mock(spec=IOAuth2Client)

        use_case = LogoutUseCase(mock_client)

        assert use_case.execute("") is False
        mock_client.revoke_token.assert_not_called()