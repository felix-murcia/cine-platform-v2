"""Tests de integración para Fase 4 de Sprint A: cookie httpOnly en /auth/token.

Verifica que el intercambio de código OAuth2 fija la cookie de sesión en el
backend y que /auth/me funciona con cookie y con Bearer.

Usa fakes para oauth2_client, jwt_service, auth_service y user_repository, por
lo que no necesita PostgreSQL ni servidor OAuth2 real.
"""
import importlib
import types

import jwt
import pytest
from fastapi.testclient import TestClient

from src.shared import config as shared_config
from src.user.domain.models import User, UserRole

import adapters.incoming.api.v1.user as user_module


class FakeOAuth2Client:
    """Cliente OAuth2 falso para el test de integración."""

    def exchange_code_for_token(self, code, code_verifier):
        return {"access_token": "oauth-access-token-123"}

    def get_userinfo(self, access_token):
        return {
            "sub": "oauth-user-1",
            "email": "ana@example.com",
            "username": "ana",
            "roles": ["ROLE_USER"],
        }


class FakeUserRepository:
    """Repositorio de usuarios en memoria."""

    def __init__(self):
        self._users = {}
        # Usuario canónico para los tests de auth cookie. exchange_token usa
        # PostgresUserRepository sobre get_session (deuda R-002/B5.1: no usa
        # el UoW), así que el ID del JWT es el ID real de Postgres, no
        # necesariamente "u1". find_by_id ignora el ID de entrada y devuelve
        # este usuario registrado.
        self._users["u1"] = User(
            id="u1",
            email="ana@example.com",
            username="ana",
            role=UserRole.USER,
            is_active=True,
            oauth_provider="oauth2",
            oauth_id="oauth-user-1",
        )

    def find_by_oauth(self, provider, oauth_id):
        return self._users.get(oauth_id)

    def save(self, user):
        user.id = "u1"
        self._users["oauth-user-1"] = user
        return user

    def find_by_id(self, user_id):
        if self._users:
            return next(iter(self._users.values()))
        return None

    def find_by_email(self, email):
        return None

    def list_paginated(self, limit, offset):
        return [], 0


class FakeUnitOfWork:
    """UoW en memoria para tests: expone .users apuntando al FakeUserRepository."""

    def __init__(self, user_repo):
        self.users = user_repo

    def commit(self):
        pass

    def rollback(self):
        pass

    def flush(self):
        pass


class FakeJWTService:
    """JWTService real envuelto para controlar la firma."""

    def __init__(self):
        self._service = __import__(
            "adapters.outgoing.services.jwt_service", fromlist=["JWTService"]
        ).JWTService(secret_key=shared_config.SECRET_KEY)

    def sign_token(self, payload):
        return self._service.sign_token(payload)

    def decode_token(self, token):
        return self._service.decode_token(token)


class FakeAuthService:
    """AuthService real envuelto."""

    def __init__(self):
        self._jwt_service = FakeJWTService()
        self._service = __import__(
            "adapters.outgoing.services.auth_service", fromlist=["AuthService"]
        ).AuthService(jwt_service=self._jwt_service)

    def verify_token(self, token):
        return self._service.verify_token(token)

    def extract_roles_from_token(self, token):
        return self._service.extract_roles_from_token(token)


class FakeRefreshTokenRepository:
    """Refresh token en memoria para tests que no prueban refresh."""

    def save(self, user_id, jti, family_id, expires_at):
        return "fake-refresh-token"

    def rotate(self, token_plain, ttl_days):
        return ("fake-refresh-token-nuevo", user_id)

    def mark_revoked(self, token_hash):
        pass

    def revoke_family(self, family_id):
        return 0

    def revoke_by_user(self, user_id):
        return 0

    def find_by_hash(self, token_hash):
        return None


def _build_client(cookie_secure="true"):
    """Construye un TestClient con fakes inyectados en el módulo de rutas y
    en las dependencias de auth (para get_current_user)."""
    importlib.reload(shared_config)
    shared_config.COOKIE_SECURE = cookie_secure == "true"

    jwt_service = FakeJWTService()
    auth_service = FakeAuthService()
    user_repo = FakeUserRepository()
    oauth2_client = FakeOAuth2Client()
    refresh_repo = FakeRefreshTokenRepository()

    user_module.oauth2_client = lambda: oauth2_client
    user_module.jwt_service = lambda: jwt_service
    user_module.user_repository = lambda: user_repo
    user_module.refresh_token_repository = lambda: refresh_repo
    # Sincronizar constantes de cookie leídas de config (recarga no las
    # actualiza automáticamente en el namespace del módulo ya importado)
    user_module.COOKIE_SECURE = shared_config.COOKIE_SECURE
    user_module.COOKIE_SAMESITE = shared_config.COOKIE_SAMESITE
    user_module.COOKIE_NAME = shared_config.COOKIE_NAME

    from server import app
    from adapters.incoming.api.v1 import auth_deps

    # Sobrescribir las dependencias que usa get_current_user.
    # get_current_user usa uow = Depends(get_uow) y luego uow.users.find_by_id,
    # así que inyectamos un UoW falso con .users = user_repo (en lugar del
    # ya inexistente auth_deps.user_repository, eliminado en la refactor a UoW).
    app.dependency_overrides[auth_deps.auth_service] = lambda: auth_service

    def _fake_uow():
        yield FakeUnitOfWork(user_repo)

    app.dependency_overrides[auth_deps.get_uow] = _fake_uow

    return TestClient(app)


def _extract_set_cookie(response):
    """Devuelve el valor de la cabecera Set-Cookie o None."""
    return response.headers.get("set-cookie")


class TestCookieEnAuthToken:
    """POST /auth/token debe fijar la cookie httpOnly."""

    def setup_method(self):
        self.client = _build_client(cookie_secure="true")

    def test_auth_token_fija_cookie_con_atributos_correctos(self):
        """Set-Cookie tiene HttpOnly, SameSite=Lax, Path=/ y Secure."""
        resp = self.client.post(
            "/api/v1/users/auth/token?code=code-abc&code_verifier=verifier-xyz"
        )
        assert resp.status_code == 200, resp.text

        cookie = _extract_set_cookie(resp)
        assert cookie is not None, "Falta Set-Cookie en la respuesta"
        lower = cookie.lower()
        assert "httponly" in lower, f"Falta HttpOnly: {cookie}"
        assert "samesite=lax" in lower, f"Falta SameSite=Lax: {cookie}"
        assert "path=/" in lower, f"Falta Path=/: {cookie}"
        assert "secure" in lower, f"Falta Secure: {cookie}"

    def test_auth_token_no_expone_token_en_cuerpo(self):
        """El cuerpo no contiene el access token para el flujo de navegador."""
        resp = self.client.post(
            "/api/v1/users/auth/token?code=code-abc&code_verifier=verifier-xyz"
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "access_token" not in body, (
            f"El cuerpo no debe exponer el token: {body}"
        )
        assert "id" in body or "email" in body, (
            f"El cuerpo debe devolver perfil: {body}"
        )

    def test_auth_me_con_cookie_devuelve_perfil(self):
        """GET /auth/me funciona con la cookie fijada (sin Authorization)."""
        resp = self.client.post(
            "/api/v1/users/auth/token?code=code-abc&code_verifier=verifier-xyz"
        )
        assert resp.status_code == 200
        cookie = _extract_set_cookie(resp)
        assert cookie is not None

        resp_me = self.client.get("/api/v1/users/auth/me", cookies={"cine_access_token": _valor_cookie(cookie)})
        assert resp_me.status_code == 200, resp_me.text
        data = resp_me.json()
        assert data["id"] == "u1"
        assert data["email"] == "ana@example.com"

    def test_auth_me_con_bearer_devuelve_perfil(self):
        """GET /auth/me funciona con Bearer (fallback para Swagger)."""
        resp = self.client.post(
            "/api/v1/users/auth/token?code=code-abc&code_verifier=verifier-xyz"
        )
        assert resp.status_code == 200
        cookie = _extract_set_cookie(resp)
        token = _valor_cookie(cookie)

        resp_me = self.client.get(
            "/api/v1/users/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp_me.status_code == 200, resp_me.text
        data = resp_me.json()
        assert data["id"] == "u1"

    def test_auth_me_sin_credenciales_es_401(self):
        """Sin cookie ni Bearer, /auth/me responde 401."""
        resp = self.client.get("/api/v1/users/auth/me")
        assert resp.status_code == 401, resp.text


def _valor_cookie(set_cookie_header):
    """Extrae el valor de la cookie (antes del primer punto y coma)."""
    return set_cookie_header.split(";")[0].split("=", 1)[1]


class TestCookieSinSecure:
    """Cuando COOKIE_SECURE=false, la cookie no lleva Secure (solo dev)."""

    def setup_method(self):
        self.client = _build_client(cookie_secure="false")

    def test_cookie_sin_secure_en_desarrollo(self):
        """Set-Cookie no tiene Secure cuando COOKIE_SECURE=false."""
        resp = self.client.post(
            "/api/v1/users/auth/token?code=code-abc&code_verifier=verifier-xyz"
        )
        assert resp.status_code == 200, resp.text
        cookie = _extract_set_cookie(resp)
        assert cookie is not None
        lower = cookie.lower()
        assert "secure" not in lower, f"Secure no debe aparecer en dev: {cookie}"
