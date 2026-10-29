"""Tests de integración para Fase 5a de Sprint A: proteccion de rutas administrativas.

Verifica:
- Sin sesion -> 401 en cada ruta protegida.
- ROLE_USER -> 403 en cada ruta protegida.
- ROLE_ADMIN -> 200/201/204 en cada ruta protegida.
- Ruta no protegida sigue accesible sin sesion.
- require_admin en aislamiento: 401 sin sesion, 403 con USER, pasa con ADMIN.

No toca /auth/refresh, ni CSRF, ni rutas de usuario (Fase 5b).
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
from infrastructure.database.models.base import Base
import infrastructure.database.models  # noqa: F401

from server import app
from adapters.incoming.api.v1 import auth_deps
from src.user.domain.models import User, UserRole


class FakeMovieRepo:
    """Repositorio de peliculas en memoria."""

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
    """Repositorio de usuarios en memoria."""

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


class FakeOptimizationQueue:
    """Cola de optimizacion en memoria (sirve también como repositorio)."""

    def __init__(self):
        self.jobs = {}

    def enqueue(self, job):
        import uuid
        job.id = uuid.uuid4()
        self.jobs[str(job.id)] = job
        return job

    def get_by_id(self, job_id):
        return self.jobs.get(str(job_id))

    def update(self, job):
        self.jobs[str(job.id)] = job
        return job

    def list_jobs(self):
        return list(self.jobs.values())


@contextlib.contextmanager
def _build_client(usuario=None):
    """TestClient con DB SQLite en memoria y get_current_user sobreescrito.

    usuario=None -> sin sesion (get_current_user lanza 401).
    usuario=User(...) -> sesion activa con ese usuario.
    """
    importlib.reload(__import__("src.shared.config", fromlist=["*"]))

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
    opt_queue = FakeOptimizationQueue()

    # Sobrescribir factories del contenedor para que no toquen PostgreSQL real
    container_module._movie_writer = movie_repo
    container_module._movie_reader = movie_repo
    container_module._serie_writer = movie_repo
    container_module._serie_reader = movie_repo
    container_module._user_repository = user_repo
    container_module._optimization_job_repository = opt_queue
    container_module._optimization_queue = opt_queue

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


class TestRequireAdminAislado:
    """require_admin en aislamiento."""

    def test_sin_sesion_es_401(self):
        with pytest.raises(HTTPException) as exc:
            auth_deps.require_admin(current_user=None)
        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED

    def test_con_usuario_user_es_403(self):
        user = User(id="u1", email="a@b.c", username="a", role=UserRole.USER,
                    roles=["ROLE_USER"], is_active=True)
        with pytest.raises(HTTPException) as exc:
            auth_deps.require_admin(current_user=user)
        assert exc.value.status_code == status.HTTP_403_FORBIDDEN

    def test_con_usuario_admin_pasa(self):
        user = User(id="u2", email="admin@b.c", username="admin", role=UserRole.ADMIN,
                    roles=["ROLE_ADMIN"], is_active=True)
        resultado = auth_deps.require_admin(current_user=user)
        assert resultado is user


class TestRutasAdministrativas:
    """Rutas protegidas con require_admin."""

    def test_sin_sesion_401_en_todas_las_rutas_protegidas(self):
        rutas = [
            ("POST", "/api/v1/catalog/movies", {"title": "T", "year": 2020}),
            ("PUT", "/api/v1/catalog/movies/1", {"title": "T2"}),
            ("DELETE", "/api/v1/catalog/movies/1", None),
            ("POST", "/api/v1/catalog/series", {"name": "S", "year": 2020}),
            ("PUT", "/api/v1/catalog/series/1", {"title": "S2"}),
            ("DELETE", "/api/v1/catalog/series/1", None),
            ("POST", "/api/v1/users", {"email": "a@b.c", "username": "a", "role": "user"}),
            ("PUT", "/api/v1/users/1", {"username": "a2"}),
        ]
        for metodo, path, body in rutas:
            with _build_client(usuario=None) as client:
                kwargs = {"json": body} if body is not None else {}
                resp = client.request(metodo, path, **kwargs)
                assert resp.status_code == status.HTTP_401_UNAUTHORIZED, (
                    f"{metodo} {path} esperaba 401, obtuvo {resp.status_code}: {resp.text}"
                )

    def test_usuario_user_403_en_todas_las_rutas_protegidas(self):
        user = User(id="u1", email="a@b.c", username="a", role=UserRole.USER,
                    roles=["ROLE_USER"], is_active=True)
        rutas = [
            ("POST", "/api/v1/catalog/movies", {"title": "T", "year": 2020}),
            ("PUT", "/api/v1/catalog/movies/1", {"title": "T2"}),
            ("DELETE", "/api/v1/catalog/movies/1", None),
            ("POST", "/api/v1/catalog/series", {"name": "S", "year": 2020}),
            ("PUT", "/api/v1/catalog/series/1", {"title": "S2"}),
            ("DELETE", "/api/v1/catalog/series/1", None),
            ("POST", "/api/v1/users", {"email": "a@b.c", "username": "a", "role": "user"}),
            ("PUT", "/api/v1/users/1", {"username": "a2"}),
        ]
        for metodo, path, body in rutas:
            with _build_client(usuario=user) as client:
                kwargs = {"json": body} if body is not None else {}
                resp = client.request(metodo, path, **kwargs)
                assert resp.status_code == status.HTTP_403_FORBIDDEN, (
                    f"{metodo} {path} esperaba 403, obtuvo {resp.status_code}: {resp.text}"
                )

    def test_usuario_admin_200_201_204_en_todas_las_rutas_protegidas(self):
        admin = User(id="u2", email="admin@b.c", username="admin", role=UserRole.ADMIN,
                     roles=["ROLE_ADMIN"], is_active=True)
        with _build_client(usuario=admin) as client:
            # POST movies -> 201
            resp = client.post("/api/v1/catalog/movies", json={"title": "T", "year": 2020})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            movie_id = resp.json()["id"]

            # PUT movies -> 200
            resp = client.put(f"/api/v1/catalog/movies/{movie_id}", json={"title": "T2"})
            assert resp.status_code == status.HTTP_200_OK, resp.text

            # DELETE movies -> 204
            resp = client.delete(f"/api/v1/catalog/movies/{movie_id}")
            assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text

            # POST series -> 201
            resp = client.post("/api/v1/catalog/series", json={"name": "S", "year": 2020})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            serie_id = resp.json()["id"]

            # PUT series -> 200
            resp = client.put(f"/api/v1/catalog/series/{serie_id}", json={"title": "S2"})
            assert resp.status_code == status.HTTP_200_OK, resp.text

            # DELETE series -> 204
            resp = client.delete(f"/api/v1/catalog/series/{serie_id}")
            assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text

            # POST users -> 201
            resp = client.post("/api/v1/users",
                               json={"email": "nuevo@b.c", "username": "nuevo", "role": "user"})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            user_id = resp.json()["id"]

            # PUT users -> 200
            resp = client.put(f"/api/v1/users/{user_id}", json={"username": "nuevo2"})
            assert resp.status_code == status.HTTP_200_OK, resp.text

    def test_ruta_no_protegida_sigue_accesible_sin_sesion(self):
        """GET /movies (listado) no esta protegida: accesible sin sesion."""
        with _build_client(usuario=None) as client:
            resp = client.get("/api/v1/catalog/movies")
            assert resp.status_code == status.HTTP_200_OK, resp.text

    def test_auth_me_sigue_requiriendo_auth_sin_sesion(self):
        """GET /auth/me no es administrativa, pero sigue requiriendo auth."""
        with _build_client(usuario=None) as client:
            resp = client.get("/api/v1/users/auth/me")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.text
