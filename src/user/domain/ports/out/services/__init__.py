"""Puertos - Servicios de autenticación y OAuth2"""

from abc import ABC, abstractmethod


class IOAuth2Client(ABC):
    """Puerto para cliente OAuth2 externo"""

    @abstractmethod
    def get_authorization_url(
        self, code_verifier: str, state: str = ""
    ) -> str | None: ...

    @abstractmethod
    def exchange_code_for_token(self, code: str, code_verifier: str) -> dict | None: ...

    @abstractmethod
    def get_userinfo(self, access_token: str) -> dict | None: ...

    @abstractmethod
    def revoke_token(self, token: str) -> bool: ...

    @abstractmethod
    def refresh_access_token(self, refresh_token: str) -> dict | None: ...

    @abstractmethod
    def generate_pkce_pair(self) -> tuple[str, str]: ...

    @abstractmethod
    def generate_state(self) -> str: ...


class IAuthService(ABC):
    """Puerto para servicio de autenticación (tokens)."""

    @abstractmethod
    def verify_token(self, token: str) -> dict | None: ...

    @abstractmethod
    def extract_roles_from_token(self, token: str) -> tuple[str, list]: ...


class IJWTService(ABC):
    """Puerto para servicio JWT"""

    @abstractmethod
    def decode_token(self, token: str) -> dict | None: ...

    @abstractmethod
    def sign_token(self, payload: dict) -> str: ...
