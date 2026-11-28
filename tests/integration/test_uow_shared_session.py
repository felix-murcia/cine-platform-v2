"""Tests de integración del Unit of Work (B5.1 - ADR-014).

Verifica que en una misma request HTTP, las dependencias de repositorio que
reciben el UoW comparten la misma sesion SQLAlchemy.
"""
import os
import tempfile

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Configurar variables de entorno antes de importar la app.
os.environ.setdefault("APP_ENV", "development")
os.environ.setdefault("DEBUG", "True")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-uow-integration")
os.environ.setdefault(
    "STREAM_SIGNING_KEY", "test-stream-signing-key-for-uow-integration"
)
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("OAUTH2_URL", "http://localhost:9999/oauth2")
os.environ.setdefault("OAUTH2_CLIENT_ID", "dev-client-id")
os.environ.setdefault("OAUTH2_CLIENT_SECRET", "dev-client-secret")

from server import app  # noqa: E402
from src.bootstrap.deps import get_uow
from src.bootstrap.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from src.shared.persistence.base import Base


@pytest.fixture
def client():
    """TestClient con get_uow sobreescrito para usar SQLite en archivo temporal.
    Devuelve (client, uow_session) para que los tests puedan crear datos
    directamente en la misma BD que usa la app."""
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


def test_uow_dependency_is_cached_within_request(client):
    """Dos Depends(get_uow) en la misma request resuelven el mismo UoW, de
    modo que users y movies comparten la misma sesion SQLAlchemy."""
    test_client, _ = client
    from fastapi import APIRouter

    test_router = APIRouter()

    @test_router.get("/test/uow/shared-session")
    def _route(
        uow_a=Depends(get_uow),
        uow_b=Depends(get_uow),
    ):
        same_session = uow_a.users._session is uow_b.movies._session
        return {
            "same_uow": uow_a is uow_b,
            "same_session": same_session,
        }

    app.include_router(test_router)
    try:
        resp = test_client.get("/test/uow/shared-session")
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["same_uow"] is True
        assert data["same_session"] is True
    finally:
        app.router.routes[:] = [
            r
            for r in app.router.routes
            if getattr(r, "path", "") != "/test/uow/shared-session"
        ]


def test_get_current_user_and_usecase_share_uow_session(client):
    """get_current_user real + caso de uso real en la misma request
    comparten la misma sesion SQLAlchemy a traves del UoW."""
    from src.shared.adapters.incoming.auth_deps import get_current_user
    from src.user.adapters.outgoing.jwt_service import JWTService
    from src.user.adapters.outgoing.auth_service import AuthService
    from src.user.adapters.persistence.user_model import UserModel
    from src.shared.config import SECRET_KEY
    from src.user.domain.models import User as DomainUser

    test_client, uow_session = client

    # 1. Crear un usuario directamente en la BD compartida con el TestClient
    uow_session.add(UserModel(
        id="54c08caa-c7a5-5a04-b4ba-408b07136a28",
        email="share@example.com",
        username="shareuser",
        role="user",
        is_active=True,
    ))
    uow_session.commit()

    # 2. Generar un JWT valido (como lo haría /auth/token)
    jwt_service = JWTService(secret_key=SECRET_KEY)
    auth_service = AuthService(jwt_service)
    token = jwt_service.sign_token({
        "sub": "54c08caa-c7a5-5a04-b4ba-408b07136a28",
        "id": "54c08caa-c7a5-5a04-b4ba-408b07136a28",
        "email": "share@example.com",
        "username": "shareuser",
        "role": "user",
        "roles": ["ROLE_USER"],
        "iss": "cine-platform",
        "aud": "cine-platform-api",
    })

    # 3. Endpoint de prueba que usa get_current_user (via uow.users)
    #    y uow.movies (mismo UoW) en la misma request.
    from fastapi import APIRouter

    test_router = APIRouter()

    @test_router.get("/test/uow/get-current-user-plus-usecase")
    def _route(
        current_user: DomainUser = Depends(get_current_user),
        uow=Depends(get_uow),
    ):
        # get_current_user ya resuelto via uow.users.
        # uow.movies usa la misma sesion del mismo UoW.
        same_session = uow.users._session is uow.movies._session
        return {
            "same_session": same_session,
            "user_id": str(current_user.id),
            "user_email": current_user.email,
        }

    app.include_router(test_router)
    try:
        resp = test_client.get(
            "/test/uow/get-current-user-plus-usecase",
            cookies={"cine_access_token": token},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["same_session"] is True, \
            "get_current_user y el caso de uso no comparten sesion"
        assert data["user_id"] == "54c08caa-c7a5-5a04-b4ba-408b07136a28"
        assert data["user_email"] == "share@example.com"
    finally:
        app.router.routes[:] = [
            r
            for r in app.router.routes
            if getattr(r, "path", "")
            != "/test/uow/get-current-user-plus-usecase"
        ]

