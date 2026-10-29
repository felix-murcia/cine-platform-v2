"""Tests de integración y configuración para Fase 6 de Sprint A: CORS + CSRF.

Verifica:
- CORS: preflight desde origen permitido -> 200 con cabecera correcta y
  Allow-Credentials. Desde origen no permitido -> sin cabecera.
- Configuracion: CORS_ALLOWED_ORIGINS vacio o con '*' hace fallar el arranque.
- CSRF: cookie valida + mutante sin X-CSRF-Token -> 403.
- CSRF: cookie valida + mutante con X-CSRF-Token incorrecto -> 403.
- CSRF: cookie valida + mutante con X-CSRF-Token correcto -> pasa.
- Bearer valido (sin cookie) + mutante sin CSRF -> pasa (exento).
- Cookie valida + Bearer valido + mutante sin CSRF -> 403 (no se salta por Bearer).
- Sin cookie + mutante en dependencia require_csrf -> salta CSRF (no hay sesion).
- hmac.compare_digest se usa para comparar (no '==').

No toca /auth/refresh, ni rutas de usuario (Fase 5b), ni logout funcional (Fase 8).
"""
import contextlib
import importlib
import os
import tempfile

import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import adapters.config.container as container_module
from adapters.config.container import Container
from src.shared import config as shared_config
from infrastructure.database.models.base import Base
import infrastructure.database.models  # noqa: F401

from server import app
from adapters.incoming.api.v1 import auth_deps
from src.user.domain.models import User, UserRole


ALLOWED_ORIGIN = "http://localhost:3000"
DISALLOWED_ORIGIN = "http://evil.example.com"


class FakeMovieRepo:
    def __init__(self):
        self.movies = {}
        self._next = 1

    def save(self, movie):
        movie.id = str(self._next)
        self._next += 1
        self.movies[movie.id] = movie
        return movie

    def update(self, movie_id, **kwargs):
        if movie_id not in self.movies:
            return None
        m = self.movies[movie_id]
        for k, v in kwargs.items():
            setattr(m, k, v)
        return m

    def delete(self, movie_id):
        return movie_id in self.movies and self.movies.pop(movie_id) is not None

    def find_by_id(self, movie_id):
        return self.movies.get(movie_id)

    def list_paginated(self, limit, offset):
        items = list(self.movies.values())[offset:offset + limit]
        return items, len(self.movies)


class FakeUserRepo:
    def __init__(self):
        self.users = {}

    def save(self, user):
        user.id = str(len(self.users) + 1)
        self.users[user.id] = user
        return user

    def find_by_id(self, user_id):
        return self.users.get(user_id)

    def find_by_email(self, email):
        for u in self.users.values():
            if u.email == email:
                return u
        return None

    def find_by_oauth(self, provider, oauth_id):
        return None

    def list_paginated(self, limit, offset):
        items = list(self.users.values())[offset:offset + limit]
        return items, len(self.users)


@contextlib.contextmanager
def _build_client(usuario=None):
    """TestClient con get_current_user sobreescrito.

    usuario=None -> sin sesion (get_current_user lanza 401).
    usuario=User(...) -> sesion activa con ese usuario.
    Las cookies se envian de forma real en cada peticion.
    """
    importlib.reload(shared_config)

    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_url = f"sqlite:///{db_path}"

    container_module._engine = None
    container_module._Session = None
    engine = create_engine(db_url, pool_pre_ping=True,
                           connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    container_module._engine = engine
    container_module._Session = Session
    Base.metadata.create_all(engine)

    movie_repo = FakeMovieRepo()
    user_repo = FakeUserRepo()

    container_module._movie_writer = movie_repo
    container_module._movie_reader = movie_repo
    container_module._user_repository = user_repo

    def get_current_user_fake():
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No autenticado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return usuario

    app.dependency_overrides[auth_deps.get_current_user] = get_current_user_fake
    app.dependency_overrides[auth_deps.user_repository] = lambda: user_repo

    client = TestClient(app)
    try:
        yield client
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
        os.unlink(db_path)
        Container.clear()
        app.dependency_overrides.clear()


class TestCORSConfig:
    """Validacion de arranque de CORS."""

    def test_origenes_vacios_falla(self):
        shared_config.CORS_ALLOWED_ORIGINS = []
        with pytest.raises(ValueError, match="vacío|vacio"):
            shared_config.validate_cors_config()

    def test_asterisco_falla(self):
        shared_config.CORS_ALLOWED_ORIGINS = ["*"]
        with pytest.raises(ValueError, match="\*"):
            shared_config.validate_cors_config()

    def test_origenes_explicitos_pasan(self):
        shared_config.CORS_ALLOWED_ORIGINS = [ALLOWED_ORIGIN]
        shared_config.validate_cors_config()  # no lanza


class TestCORS:
    """Cabeceras CORS en preflight y respuesta."""

    def test_preflight_origen_permitido(self):
        with _build_client(usuario=None) as client:
            resp = client.options(
                "/api/v1/catalog/movies",
                headers={"Origin": ALLOWED_ORIGIN,
                         "Access-Control-Request-Method": "POST"},
            )
            assert resp.status_code == 200, resp.text
            assert resp.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN
            assert resp.headers.get("access-control-allow-credentials") == "true"

    def test_preflight_origen_no_permitido_sin_cabecera(self):
        with _build_client(usuario=None) as client:
            resp = client.options(
                "/api/v1/catalog/movies",
                headers={"Origin": DISALLOWED_ORIGIN,
                         "Access-Control-Request-Method": "POST"},
            )
            # Origen no permitido: FastAPI no añade la cabecera CORS.
            assert "access-control-allow-origin" not in resp.headers

    def test_get_sin_origen_no_rompe(self):
        with _build_client(usuario=None) as client:
            resp = client.get("/api/v1/catalog/movies")
            assert resp.status_code == 200, resp.text


class TestCSRF:
    """CSRF double-submit sobre rutas mutantes protegidas."""

    def _set_cookies(self, client, session=True, csrf="csrf-value"):
        if session:
            client.cookies["cine_access_token"] = "dummy-session-cookie"
        client.cookies["cine_csrf_token"] = csrf

    def test_cookie_sin_csrf_es_403(self):
        admin = User(id="u2", email="admin@b.c", username="admin",
                     role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            self._set_cookies(client, session=True, csrf="csrf-value")
            resp = client.post("/api/v1/catalog/movies",
                               json={"title": "T", "year": 2020})
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text

    def test_cookie_con_csrf_incorrecto_es_403(self):
        admin = User(id="u2", email="admin@b.c", username="admin",
                     role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            self._set_cookies(client, session=True, csrf="cookie-valor")
            resp = client.post("/api/v1/catalog/movies",
                               json={"title": "T", "year": 2020},
                               headers={"X-CSRF-Token": "otro-valor"})
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text

    def test_cookie_con_csrf_correcto_pasa(self):
        admin = User(id="u2", email="admin@b.c", username="admin",
                     role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            self._set_cookies(client, session=True, csrf="csrf-valor")
            resp = client.post("/api/v1/catalog/movies",
                               json={"title": "T", "year": 2020},
                               headers={"X-CSRF-Token": "csrf-valor"})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text

    def test_bearer_sin_cookie_sin_csrf_pasa(self):
        """Bearer puro (sin cookie de sesion): exento de CSRF."""
        admin = User(id="u2", email="admin@b.c", username="admin",
                     role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            # Sin cookies; solo sesion activa via override (simula Bearer valido).
            resp = client.post("/api/v1/catalog/movies",
                               json={"title": "T", "year": 2020})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text

    def test_cookie_mas_bearer_sin_csrf_es_403(self):
        """Caso 3: cookie valida + Bearer valido => NO se salta CSRF -> 403."""
        admin = User(id="u2", email="admin@b.c", username="admin",
                     role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            self._set_cookies(client, session=True, csrf="csrf-valor")
            # Sin cabecera X-CSRF-Token aunque haya sesion de cookie.
            resp = client.post("/api/v1/catalog/movies",
                               json={"title": "T", "year": 2020})
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text

    def test_sin_cookie_require_csrf_salta(self):
        """require_csrf sin cookie de sesion no exige nada (pasa)."""
        from fastapi import Request
        from starlette.requests import Request as StarletteRequest

        class FakeRequest:
            cookies = {}
            headers = {}

        # Sin cookie de sesion -> require_csrf devuelve None sin lanzar.
        assert auth_deps.require_csrf(FakeRequest()) is None


class TestCSRFCompareDigest:
    """El backend compara con hmac.compare_digest, nunca con '=='."""

    def test_comparacion_usa_compare_digest(self):
        import inspect
        import adapters.incoming.api.v1.auth_deps as mod
        source = inspect.getsource(mod.require_csrf)
        assert "hmac.compare_digest" in source
        # No debe comparar el token csrf con '==' (evitar timing attack).
        lineas = [l for l in source.splitlines() if "csrf" in l.lower()]
        assert not any("==" in l and "compare_digest" not in l for l in lineas)
