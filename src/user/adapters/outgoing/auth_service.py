"""Adaptador de salida auth - verificación de tokens JWT"""

from src.user.domain.ports.out.services import IAuthService, IJWTService


class AuthService(IAuthService):
    """Servicio de autenticación: verificación de token y extracción de roles."""

    def __init__(self, jwt_service: IJWTService):
        self._jwt_service = jwt_service

    def verify_token(self, token: str) -> dict | None:
        return self._jwt_service.decode_token(token)

    def extract_roles_from_token(self, token: str) -> tuple[str, list]:
        payload = self._jwt_service.decode_token(token)
        if payload is None:
            return "", []
        return str(payload.get("sub", "")), list(payload.get("roles", []))
