"""Puertos - Servicios de autenticación y OAuth2"""
from typing import Dict, Optional, Tuple


class IOAuth2Client:
    """Puerto para cliente OAuth2 externo"""

    def get_authorization_url(self, code_verifier: str, state: str = "") -> Optional[str]: ...

    def exchange_code_for_token(self, code: str, code_verifier: str) -> Optional[Dict]: ...

    def get_userinfo(self, access_token: str) -> Optional[Dict]: ...

    def revoke_token(self, token: str) -> bool: ...

    def refresh_access_token(self, refresh_token: str) -> Optional[Dict]: ...

    def generate_pkce_pair(self) -> Tuple[str, str]: ...

    def generate_state(self) -> str: ...


class IAuthService:
    """Puerto para servicio de autenticación (tokens)."""

    def verify_token(self, token: str) -> Optional[Dict]: ...

    def extract_roles_from_token(self, token: str) -> Tuple[str, list]: ...


class IJWTService:
    """Puerto para servicio JWT"""

    def decode_token(self, token: str) -> Optional[Dict]: ...

    def sign_token(self, payload: Dict) -> str: ...


class IGoogleAuthProvider:
    """Puerto para verificar un ID token de Google y obtener el perfil del usuario."""

    def verify_id_token(self, id_token: str) -> Optional[Dict]: ...