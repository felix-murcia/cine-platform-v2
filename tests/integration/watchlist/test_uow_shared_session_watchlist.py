"""Tests de integracion de UoW compartido para watchlist (R-002a).

Verifica que en una misma request HTTP, get_current_user y uow.favorites /
uow.watch_history comparten la misma sesion SQLAlchemy a traves del UoW.

Patron replicado de tests/integration/test_uow_shared_session.py (B5.1).
"""
import os
import tempfile

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Configurar variables de entorno antes de importar la app.
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DEBUG", "True")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-uow-watchlist")
os.environ.setdefault(
    "STREAM_SIGNING_KEY", "test-stream-signing-key-for-uow-watchlist"
)
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("OAUTH2_URL", "http://localhost:9999/oauth2")
os.environ.setdefault("OAUTH2_CLIENT_ID", "dev-client-id")
os.environ.setdefault("OAUTH2_CLIENT_SECRET", "dev-client-secret")

from server import app  # noqa: E402
from adapters.incoming.api.v1.auth_deps import get_current_user
from adapters.incoming.api.v1.deps import get_uow
from adapters.outgoing.repositories.postgresql.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from infrastructure.database.models import Base
from infrastructure.database.models.user import UserModel
from src.shared.config import SECRET_KEY
from src.user.domain.models import User as DomainUser


@pytest.fixture
def client():
    """TestClient con get_uow sobreescrito para usar SQLite en archivo temporal."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    uow_session = SessionLocal()

    def _get_uow_test():
        uow = SqlAlchemyUnitOfWork(uow_session)
        try:
            yield uow
        except Exception:
            uow.rollback()
            raise
        else:
            uow.commit()

    app.dependency_overrides[get_uow] = _get_uow_test
    try:
        yield TestClient(app), uow_session
    finally:
        app.dependency_overrides.clear()
        uow_session.close()
        os.unlink(db_path)


def test_get_current_user_and_watchlist_share_uow_session(client):
    """get_current_user real + uow.favorites / uow.watch_history en la misma
    request comparten la misma sesion SQLAlchemy a traves del UoW."""
    from adapters.outgoing.services.jwt_service import JWTService
    from adapters.outgoing.services.auth_service import AuthService

    test_client, uow_session = client

    # 1. Crear un usuario directamente en la BD compartida con el TestClient
    #    (id UUID valido: _usuario_id_session hace UUID(str(current_user.id)))
    test_user_id = "00000000-0000-0000-0000-000000000001"
    uow_session.add(UserModel(
        id=test_user_id,
        email="wl-share@example.com",
        username="wlshareuser",
        role="user",
        is_active=True,
    ))
    uow_session.commit()

    # 2. Generar un JWT valido (como lo haría /auth/token)
    jwt_service = JWTService(secret_key=SECRET_KEY)
    auth_service = AuthService(jwt_service)
    token = jwt_service.sign_token({
        "sub": test_user_id,
        "id": test_user_id,
        "email": "wl-share@example.com",
        "username": "wlshareuser",
        "role": "user",
        "roles": ["ROLE_USER"],
        "iss": "cine-platform",
        "aud": "cine-platform-api",
    })

    # 3. Endpoint de prueba que usa get_current_user (via uow.users)
    #    y uow.favorites / uow.watch_history (mismo UoW) en la misma request.
    test_router = APIRouter()

    @test_router.get("/test/uow/watchlist-shared-session")
    def _route(
        current_user: DomainUser = Depends(get_current_user),
        uow=Depends(get_uow, use_cache=True),
    ):
        same_favorites = uow.favorites._session is uow.users._session
        same_history = uow.watch_history._session is uow.users._session
        return {
            "same_session_favorites": same_favorites,
            "same_session_history": same_history,
            "user_id": str(current_user.id),
            "user_email": current_user.email,
        }

    app.include_router(test_router)
    try:
        resp = test_client.get(
            "/test/uow/watchlist-shared-session",
            cookies={"cine_access_token": token},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["same_session_favorites"] is True, \
            "get_current_user y uow.favorites no comparten sesion"
        assert data["same_session_history"] is True, \
            "get_current_user y uow.watch_history no comparten sesion"
        assert data["user_id"] == test_user_id
        assert data["user_email"] == "wl-share@example.com"
    finally:
        app.router.routes[:] = [
            r
            for r in app.router.routes
            if getattr(r, "path", "")
            != "/test/uow/watchlist-shared-session"
        ]


def test_watchlist_routes_return_200_with_uow(client):
    """Las rutas reales de watchlist responden 200 con UoW (no 500 por sesion
    ausente ni 401 por sesion mal resuelta)."""
    from adapters.outgoing.services.jwt_service import JWTService
    from adapters.outgoing.services.auth_service import AuthService

    test_client, uow_session = client

    # Crear usuario (id UUID valido para _usuario_id_session)
    test_user_id = "00000000-0000-0000-0000-000000000002"
    uow_session.add(UserModel(
        id=test_user_id,
        email="wl-200@example.com",
        username="wl200user",
        role="user",
        is_active=True,
    ))
    uow_session.commit()

    # Generar JWT
    jwt_service = JWTService(secret_key=SECRET_KEY)
    auth_service = AuthService(jwt_service)
    token = jwt_service.sign_token({
        "sub": test_user_id,
        "id": test_user_id,
        "email": "wl-200@example.com",
        "username": "wl200user",
        "role": "user",
        "roles": ["ROLE_USER"],
        "iss": "cine-platform",
        "aud": "cine-platform-api",
    })

    cookies = {"cine_access_token": token}

    # GET /watchlist/favorites/me -> 200 (lista vacia)
    resp = test_client.get("/api/v1/watchlist/favorites/me", cookies=cookies)
    assert resp.status_code == 200, resp.text
    assert resp.json() == []

    # GET /watchlist/history/me -> 200 (lista vacia)
    resp = test_client.get("/api/v1/watchlist/history/me", cookies=cookies)
    assert resp.status_code == 200, resp.text
    assert resp.json() == []
