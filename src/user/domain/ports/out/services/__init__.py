"""Puertos - Servicios de autenticación y OAuth2"""

from typing import Dict, Optional, Tuple


class IOAuth2Client:
    """Puerto para cliente OAuth2 externo"""

    def get_authorization_url(
        self, code_verifier: str, state: str = ""
    ) -> str | None: ...

    def exchange_code_for_token(self, code: str, code_verifier: str) -> dict | None: ...

    def get_userinfo(self, access_token: str) -> dict | None: ...

    def revoke_token(self, token: str) -> bool: ...

    def refresh_access_token(self, refresh_token: str) -> dict | None: ...

    def generate_pkce_pair(self) -> tuple[str, str]: ...

    def generate_state(self) -> str: ...


class IAuthService:
    """Puerto para servicio de autenticación (tokens)."""

    def verify_token(self, token: str) -> dict | None: ...

    def extract_roles_from_token(self, token: str) -> tuple[str, list]: ...


class IJWTService:
    """Puerto para servicio JWT"""

    def decode_token(self, token: str) -> dict | None: ...

    def sign_token(self, payload: dict) -> str: ...
