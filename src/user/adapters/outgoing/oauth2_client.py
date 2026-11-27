"""Adaptador de salida OAuth2 - cliente HTTP contra el servidor OAuth2 externo"""

import base64
import hashlib
import logging
import secrets

import httpx

logger = logging.getLogger(__name__)

from src.user.domain.ports.out.services import IOAuth2Client


class OAuth2Client(IOAuth2Client):
    """Cliente OAuth2/PKCE que se comunica por HTTP con el servidor OAuth2.

    Soporta endpoints configurables para compatibilidad con Keycloak, Spring
    Authorization Server y otros proveedores OIDC.
    """

    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        redirect_uri: str | None = None,
        timeout: float = 10.0,
        public_base_url: str | None = None,
        authorize_endpoint: str = "/authorize",
        token_endpoint: str = "/token",
        userinfo_endpoint: str = "/userinfo",
        revoke_endpoint: str = "/revoke",
    ):
        self._base_url = base_url.rstrip("/")
        # URL que ve el navegador. En Docker la interna (nombre de servicio)
        # no resuelve desde el host, así que la autorización usa esta.
        self._public_base_url = (public_base_url or base_url).rstrip("/")
        self._client_id = client_id
        self._client_secret = client_secret
        self._redirect_uri = redirect_uri or "http://localhost:3001/auth/callback"
        self._authorize_endpoint = authorize_endpoint.lstrip("/")
        self._token_endpoint = token_endpoint.lstrip("/")
        self._userinfo_endpoint = userinfo_endpoint.lstrip("/")
        self._revoke_endpoint = revoke_endpoint.lstrip("/")
        self._client = httpx.Client(base_url=self._base_url, timeout=timeout)

    # --- IOAuth2Client -------------------------------------------------

    def get_authorization_url(self, code_verifier: str, state: str = "") -> str | None:
        from urllib.parse import urlencode

        challenge = self._pkce_challenge(code_verifier)
        params = {
            "response_type": "code",
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "scope": "openid profile email",
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "state": state,
        }
        return f"{self._public_base_url}/{self._authorize_endpoint}?{urlencode(params)}"

    def exchange_code_for_token(self, code: str, code_verifier: str) -> dict | None:
        try:
            data = {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self._redirect_uri,
                "client_id": self._client_id,
                "code_verifier": code_verifier,
            }
            resp = self._client.post(
                f"/{self._token_endpoint}",
                data=data,
                auth=(self._client_id, self._client_secret),
            )
            resp.raise_for_status()
            return resp.json()
        except Exception:
            logger.exception("OAuth2 request failed")
            return None

    def get_userinfo(self, access_token: str) -> dict | None:
        try:
            resp = self._client.get(
                f"/{self._userinfo_endpoint}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            resp.raise_for_status()
            return resp.json()
        except Exception:
            logger.exception("OAuth2 request failed")
            return None

    def revoke_token(self, token: str) -> bool:
        try:
            resp = self._client.post(
                f"/{self._revoke_endpoint}",
                data={
                    "token": token,
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                },
            )
            return resp.status_code == 200
        except Exception:
            logger.exception("OAuth2 revoke failed")
            return False

    def refresh_access_token(self, refresh_token: str) -> dict | None:
        try:
            data = {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self._client_id,
            }
            resp = self._client.post(
                f"/{self._token_endpoint}",
                data=data,
                auth=(self._client_id, self._client_secret),
            )
            resp.raise_for_status()
            return resp.json()
        except Exception:
            logger.exception("OAuth2 request failed")
            return None

    def generate_pkce_pair(self) -> tuple[str, str]:
        code_verifier = (
            base64.urlsafe_b64encode(secrets.token_bytes(32))
            .rstrip(b"=")
            .decode("ascii")
        )
        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return code_verifier, code_challenge

    def generate_state(self) -> str:
        return (
            base64.urlsafe_b64encode(secrets.token_bytes(16))
            .rstrip(b"=")
            .decode("ascii")
        )

    # --- helpers -------------------------------------------------------

    @staticmethod
    def _pkce_challenge(code_verifier: str) -> str:
        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
