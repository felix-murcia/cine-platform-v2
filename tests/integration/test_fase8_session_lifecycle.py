"""Tests de integración y configuración para Fase 8 de Sprint A: ciclo de vida de sesión.

Verifica:
- /auth/callback fija cine_refresh_token (ademas de cine_access_token y cine_csrf_token).
- /auth/refresh con refresh valido -> nuevas cookies, nuevo JWT con iss/aud, refresh viejo revocado.
- /auth/refresh reutilizando refresh revocado -> 401 y toda la familia revocada.
- /auth/refresh con refresh caducado -> 401.
- /auth/refresh sin cookie -> 401.
- /auth/logout borra cookies y revoca refresh.
- /auth/logout sin CSRF -> 403.
- SECRET_KEY por defecto en APP_ENV=production -> validate_secret_key falla.

No toca rutas de negocio, ni /auth/login-url, ni CSRF (ya en Fase 6).
"""
import contextlib
import hashlib
import importlib
import os
import tempfile
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import jwt
import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient

import adapters.config.container as container_module
from adapters.config.container import Container
from src.shared import config as shared_config
from server import app
from src.user.domain.models import User, UserRole


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class FakeRefreshRepo:
    """Fake de refresh tokens con familias y rotacion."""

    def __init__(self):
        # token_hash -> {user_id, family_id, jti, revoked, expires_at}
        self.tokens = {}
        self.plain_by_hash = {}

    def save(self, user_id, jti, family_id, expires_at):
        plain = f"refresh-{len(self.tokens)+1}"
        self.tokens[_hash(plain)] = {
            "user_id": user_id, "family_id": family_id, "jti": jti,
            "revoked": False, "expires_at": expires_at,
        }
        self.plain_by_hash[_hash(plain)] = plain
        return plain

    def find_by_hash(self, token_hash):
        t = self.tokens.get(token_hash)
        if t is None:
            return None
        return (t["user_id"], t["jti"], t["family_id"], t["expires_at"], None if not t["revoked"] else datetime.now(timezone.utc))

    def mark_revoked(self, token_hash):
        t = self.tokens.get(token_hash)
        if t is not None and not t["revoked"]:
            t["revoked"] = True

    def revoke_family(self, family_id):
        count = 0
        for t in self.tokens.values():
            if t["family_id"] == family_id and not t["revoked"]:
                t["revoked"] = True
                count += 1
        return count

    def revoke_by_user(self, user_id):
        count = 0
        for t in self.tokens.values():
            if t["user_id"] == user_id and not t["revoked"]:
                t["revoked"] = True
                count += 1
        return count

    def rotate(self, token_plain, ttl_days):
        token_hash = _hash(token_plain)
        found = self.find_by_hash(token_hash)
        if found is None:
            return None
        user_id, jti, family_id, expires_at, revoked_at = found
        if revoked_at is not None:
            self.revoke_family(family_id)
            return None
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at is not None and expires_at < datetime.now(timezone.utc):
            return None
        self.mark_revoked(token_hash)
        new_plain = self.save(user_id, f"jti-{len(self.tokens)+1}", family_id,
                              datetime.now(timezone.utc) + timedelta(days=ttl_days))
        return (new_plain, user_id)


class FakeUserRepo:
    def __init__(self, user):
        self.user = user

    def find_by_id(self, user_id):
        return self.user

    def find_by_oauth(self, provider, oauth_id):
        return self.user


class FakeUoW:
    """UoW falso con los repos de user/refresh en memoria (R-002d-2)."""

    def __init__(self, users, refresh_tokens):
        self.users = users
        self.refresh_tokens = refresh_tokens


class RealJWT:
    def __init__(self):
        from adapters.outgoing.services.jwt_service import JWTService
        self._svc = JWTService(secret_key="test-secret-cine-platform", expire_minutes=15)

    def sign_token(self, payload):
        return self._svc.sign_token(payload)


@contextlib.contextmanager
def _build_client(refresh_repo, user_repo, jwt_svc, usuario=None):
    importlib.reload(shared_config)

    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    def get_current_user_fake():
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No autenticado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return usuario

    import server as _server
    _server.app.dependency_overrides = {}

    app.dependency_overrides = {}
    app.dependency_overrides[__import__("adapters.incoming.api.v1.auth_deps", fromlist=["get_current_user"]).get_current_user] = get_current_user_fake

    # user.py consume repos a traves del UoW (R-002d-2): se inyecta un UoW
    # falso con los mismos repos en memoria que antes se parcheaban.
    from adapters.incoming.api.v1.deps import get_uow

    fake_uow = FakeUoW(users=user_repo, refresh_tokens=refresh_repo)
    app.dependency_overrides[get_uow] = lambda: fake_uow

    patchers = [
        patch("adapters.incoming.api.v1.user.jwt_service", new=lambda: jwt_svc),
    ]
    for p in patchers:
        p.start()

    client = TestClient(app)
    try:
        yield client
    finally:
        for p in reversed(patchers):
            p.stop()
        Container.clear()
        app.dependency_overrides.clear()
        os.unlink(db_path)


USER = User(
    id="u1", email="a@b.c", username="usuario_a",
    role=UserRole.USER, roles=["ROLE_USER"], is_active=True,
)


class TestAuthTokenEmiteRefresh:
    """GET /auth/callback emite access + refresh + CSRF."""

    def test_token_fija_todas_las_cookies(self):
        """Mockea OAuth2 y verifica que /auth/callback fija cine_refresh_token."""
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        mock_oauth = MagicMock()
        mock_oauth.exchange_code_for_token.return_value = {"access_token": "oauth-access-token"}
        mock_oauth.get_userinfo.return_value = {
            "sub": "oauth-123", "email": "a@b.c", "username": "usuario_a",
            "roles": ["ROLE_USER"],
        }

        with patch("adapters.incoming.api.v1.user.oauth2_client", new=lambda: mock_oauth):
            with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
                resp = client.get(
                    "/api/v1/users/auth/callback",
                    params={"code": "code-xyz", "state": "s"},
                    headers={"cookie": "cv_s=verifier-abc"},
                )
                assert resp.status_code == status.HTTP_200_OK, resp.text

                # Ver cookies fijadas
                set_cookie = resp.headers.get("set-cookie", "")
                nombres = [c.split("=")[0] for c in set_cookie.split(",")]
                # FastAPI puede unir varias Set-Cookie en una cabecera separadas por ,
                # o enviar varias cabeceras. Buscamos por nombre.
                assert "cine_access_token" in resp.headers.get("set-cookie", "")
                assert "cine_csrf_token" in resp.headers.get("set-cookie", "")
                assert "cine_refresh_token" in resp.headers.get("set-cookie", "")

                # El refresh cookie debe tener Path=/api/v1/users/auth y HttpOnly
                cookies_header = resp.headers.get("set-cookie", "")
                assert "HttpOnly" in cookies_header
                assert "Path=/api/v1/users/auth" in cookies_header

                # El JWT de access (en la cookie) no esta accesible, pero el cuerpo
                # no devuelve el token. Verificamos que el refresh cookie exista.
                assert refresh_repo.tokens, "debe haberse guardado un refresh"


class TestRefresh:
    """POST /auth/refresh con rotacion."""

    def _poner_refresh_valido(self, refresh_repo, family_id="fam-1"):
        """Inserta un refresh valido y devuelve su valor plano."""
        return refresh_repo.save(
            user_id="u1", jti="jti-1", family_id=family_id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

    def test_refresh_valido_rotacion(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        plain = self._poner_refresh_valido(refresh_repo)
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_refresh_token"] = plain
            resp = client.post("/api/v1/users/auth/refresh")
            assert resp.status_code == status.HTTP_200_OK, resp.text

            # Nuevo JWT con iss/aud
            body = resp.json()
            assert "access_token" in body
            payload = jwt.decode(
                body["access_token"], "test-secret-cine-platform",
                algorithms=["HS256"], issuer="cine-platform",
                audience="cine-platform-api",
            )
            assert payload["iss"] == "cine-platform"
            assert payload["aud"] == "cine-platform-api"
            assert payload["sub"] == "u1"

            # Cookies nuevas fijadas
            cookies = resp.headers.get("set-cookie", "")
            assert "cine_access_token" in cookies
            assert "cine_refresh_token" in cookies
            assert "Path=/api/v1/users/auth" in cookies

            # El refresh viejo fue revocado y uno nuevo guardado
            assert refresh_repo.tokens[_hash(plain)]["revoked"] is True
            nuevos = [h for h, t in refresh_repo.tokens.items() if not t["revoked"]]
            assert len(nuevos) == 1, "debe quedar exactamente un refresh activo"

    def test_refresh_reutilizado_revoca_familia(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        plain = self._poner_refresh_valido(refresh_repo)
        # Usarlo una vez (rota, queda uno nuevo activo)
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_refresh_token"] = plain
            resp = client.post("/api/v1/users/auth/refresh")
            assert resp.status_code == status.HTTP_200_OK, resp.text

        # Ahora reutilizar el refresh YA REVOCADO (el primero) -> 401 + familia revocada
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_refresh_token"] = plain
            resp = client.post("/api/v1/users/auth/refresh")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.text

        # Toda la familia debe estar revocada
        assert all(t["revoked"] for t in refresh_repo.tokens.values()), "familia revocada"

    def test_refresh_caducado_401(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        plain = refresh_repo.save(
            user_id="u1", jti="jti-exp", family_id="fam-exp",
            expires_at=datetime.now(timezone.utc) - timedelta(days=1),
        )
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_refresh_token"] = plain
            resp = client.post("/api/v1/users/auth/refresh")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.text

    def test_refresh_sin_cookie_401(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            resp = client.post("/api/v1/users/auth/refresh")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.text


class TestLogout:
    """POST /auth/logout."""

    def _poner_refresh_valido(self, refresh_repo, family_id="fam-1"):
        """Inserta un refresh valido y devuelve su valor plano."""
        return refresh_repo.save(
            user_id="u1", jti="jti-1", family_id=family_id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

    def test_logout_borra_cookies_y_revoca_refresh(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        plain = self._poner_refresh_valido(refresh_repo)
        # CSRF cookie valida para que require_csrf pase (hay sesion de cookie)
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_access_token"] = "access-valor"
            client.cookies["cine_csrf_token"] = "csrf-valor"
            client.cookies["cine_refresh_token"] = plain
            resp = client.post(
                "/api/v1/users/auth/logout",
                headers={"X-CSRF-Token": "csrf-valor"},
            )
            assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text

            # Cookies borradas (expiracion pasada)
            cookies = resp.headers.get("set-cookie", "")
            assert "cine_access_token" in cookies
            assert "cine_csrf_token" in cookies
            assert "cine_refresh_token" in cookies
            # Cookie borrada: valor vacio y expiracion en el pasado (expires=).
            assert 'cine_access_token=""; expires=' in cookies
            assert 'cine_csrf_token=""; expires=' in cookies
            assert 'cine_refresh_token=""; expires=' in cookies

            # Refresh revocado
            assert refresh_repo.tokens[_hash(plain)]["revoked"] is True

    def test_logout_sin_csrf_es_403(self):
        refresh_repo = FakeRefreshRepo()
        user_repo = FakeUserRepo(USER)
        jwt_svc = RealJWT()

        plain = self._poner_refresh_valido(refresh_repo)
        with _build_client(refresh_repo, user_repo, jwt_svc, usuario=USER) as client:
            client.cookies["cine_access_token"] = "access-valor"
            client.cookies["cine_refresh_token"] = plain
            # Sin cine_csrf_token ni cabecera X-CSRF-Token
            resp = client.post("/api/v1/users/auth/logout")
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text


class TestConfig:
    """Validacion de arranque de SECRET_KEY."""

    def test_secret_key_default_en_produccion_falla(self):
        shared_config.APP_ENV = "production"
        shared_config.SECRET_KEY = shared_config.DEFAULT_SECRET_KEY
        with pytest.raises(ValueError, match="por defecto|predeterminado"):
            shared_config.validate_secret_key()

    def test_secret_key_correcto_en_produccion_pasa(self):
        shared_config.APP_ENV = "production"
        shared_config.SECRET_KEY = "clave-real-de-produccion-12345"
        shared_config.validate_secret_key()  # no lanza

    def test_secret_key_default_en_dev_pasa(self):
        shared_config.APP_ENV = "development"
        shared_config.SECRET_KEY = shared_config.DEFAULT_SECRET_KEY
        shared_config.validate_secret_key()  # no lanza en dev
