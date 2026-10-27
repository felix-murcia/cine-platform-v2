"""Tests TDD para US-002: Mantener sesión válida"""
from unittest.mock import Mock

from src.user.application.use_cases.verify_token import VerifyTokenUseCase
from src.user.domain.ports.out.services import IAuthService


class TestUS002VerifySession:
    """US-002 - Mantener sesión válida"""

    def test_verify_token_returns_user_data(self):
        """RED: El caso de uso debe verificar el token y retornar datos del usuario"""
        mock_auth_service = Mock(spec=IAuthService)
        mock_auth_service.verify_token.return_value = {
            "sub": "user123",
            "email": "test@example.com",
            "roles": ["ROLE_USER"],
        }

        use_case = VerifyTokenUseCase(mock_auth_service)
        result = use_case.execute("valid-jwt-token")

        assert result is not None
        assert "sub" in result
        assert result["email"] == "test@example.com"

    def test_verify_token_detects_invalid(self):
        """RED: El caso de uso debe detectar tokens inválidos"""
        mock_auth_service = Mock(spec=IAuthService)
        mock_auth_service.verify_token.return_value = None

        use_case = VerifyTokenUseCase(mock_auth_service)
        result = use_case.execute("invalid-jwt-token")

        assert result is None

    def test_verify_token_delegates_to_auth_service(self):
        """RED: Debe delegarse al auth service"""
        mock_auth_service = Mock(spec=IAuthService)
        mock_auth_service.verify_token.return_value = {"sub": "user456"}

        use_case = VerifyTokenUseCase(mock_auth_service)
        use_case.execute("token")

        mock_auth_service.verify_token.assert_called_once_with("token")