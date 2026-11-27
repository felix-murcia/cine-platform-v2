"""Completa el login OAuth2: canjea el código y abre la sesión (ADR-021)."""

import base64
import json
import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from src.user.application.use_cases.session_tokens import (
    SessionTokens,
    sign_access_token,
)
from src.user.domain.exceptions import InactiveUserError, OAuthLoginError
from src.user.domain.models import (
    User,
    UserRole,
    extract_roles_from_userinfo,
    has_admin_role,
)
from src.user.domain.ports.out.repositories import (
    IUserRepository,
    IUserWriter,
)
from src.user.domain.ports.out.repositories.refresh_token import (
    IRefreshTokenRepository,
)
from src.user.domain.ports.out.services import IJWTService, IOAuth2Client

logger = logging.getLogger(__name__)


def _decode_jwt_payload(token: str) -> dict:
    """Payload de un JWT sin verificar la firma.

    Spring OAuth2 pone los roles (authorities) dentro del access_token y no en
    /userinfo.
    """
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return {}
        payload = parts[1] + "=" * (4 - len(parts[1]) % 4)
        return json.loads(base64.urlsafe_b64decode(payload))
    except ValueError:
        logger.warning("Payload del access_token ilegible", exc_info=True)
        return {}


def _provider_roles(user_info: dict, access_token: str) -> list[str]:
    """Retirar el rol ADMIN exige que tampoco lo declare el token."""
    roles = extract_roles_from_userinfo(user_info)
    if has_admin_role(roles):
        return roles
    jwt_roles = extract_roles_from_userinfo(_decode_jwt_payload(access_token))
    if has_admin_role(jwt_roles) or roles == ["ROLE_USER"]:
        return jwt_roles
    return roles


class CompleteOAuthLoginUseCase:
    def __init__(
        self,
        oauth2_client: IOAuth2Client,
        user_reader: IUserRepository,
        user_writer: IUserWriter,
        refresh_tokens: IRefreshTokenRepository,
        signer: IJWTService,
        refresh_ttl_days: int,
    ):
        self._oauth2_client = oauth2_client
        self._user_reader = user_reader
        self._user_writer = user_writer
        self._refresh_tokens = refresh_tokens
        self._signer = signer
        self._refresh_ttl_days = refresh_ttl_days

    def execute(self, code: str, code_verifier: str) -> SessionTokens:
        oauth_token = self._exchange(code, code_verifier)
        access_token = oauth_token["access_token"]
        user_info = self._oauth2_client.get_userinfo(access_token)
        if not user_info:
            raise OAuthLoginError("Failed to get user info from OAuth2 server")
        roles = _provider_roles(user_info, access_token)
        user = self._linked_user(user_info)
        if not user.is_active:
            raise InactiveUserError("Usuario inactivo")
        # El proveedor OAuth2 decide el rol de administrador (ADR-021).
        if user.apply_provider_roles(roles):
            user = self._user_writer.update(user)
        return SessionTokens(
            access_token=sign_access_token(self._signer, user, roles),
            refresh_token=self._new_refresh_token(user),
            provider_token=oauth_token.get("refresh_token") or access_token,
        )

    def _exchange(self, code: str, code_verifier: str) -> dict:
        oauth_token = self._oauth2_client.exchange_code_for_token(code, code_verifier)
        if not oauth_token:
            raise OAuthLoginError("Failed to exchange code for token")
        if not oauth_token.get("access_token"):
            raise OAuthLoginError("No access token from OAuth2 server")
        return oauth_token

    def _linked_user(self, user_info: dict) -> User:
        """Usuario local vinculado al proveedor; se crea en el primer acceso."""
        oauth_id = str(user_info.get("sub", user_info.get("id", "")))
        if not oauth_id:
            raise OAuthLoginError("No user id from OAuth2 server")
        user = self._user_reader.find_by_oauth("oauth2", oauth_id)
        if user is not None:
            return user
        email = str(user_info.get("email", ""))
        if not email.strip():
            raise OAuthLoginError("No email from OAuth2 server")
        return self._user_writer.save(
            User(
                email=email,
                username=str(user_info.get("username", email)) or email,
                role=UserRole.USER,
                oauth_provider="oauth2",
                oauth_id=oauth_id,
            )
        )

    def _new_refresh_token(self, user: User) -> str:
        return self._refresh_tokens.save(
            user_id=str(user.id),
            jti=str(uuid4()),
            family_id=str(uuid4()),
            expires_at=datetime.now(UTC) + timedelta(days=self._refresh_ttl_days),
        )
