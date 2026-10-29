"""Tests de integración del Unit of Work (B5.1 - ADR-014).

Verifica que en una misma request HTTP, las dependencias de repositorio que
reciben el UoW comparten la misma sesion SQLAlchemy.
"""
import os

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
from adapters.incoming.api.v1.deps import (
    get_uow,
    get_user_repository,
    get_movie_reader,
)
from adapters.outgoing.repositories.postgresql.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from infrastructure.database.models import Base


@pytest.fixture
def client() -> TestClient:
    """TestClient con get_uow sobreescrito para usar sesion SQLite en memoria."""
    engine = create_engine("sqlite:///:memory:")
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
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        uow_session.close()


def test_uow_dependency_shares_session_across_repositories(client: TestClient):
    """get_user_repository y get_movie_reader comparten la misma sesion
    cuando dependen de get_uow en la misma request."""
    from fastapi import APIRouter

    test_router = APIRouter()

    @test_router.get("/test/uow/shared-session")
    def _route(
        user_repo=Depends(get_user_repository),
        movie_repo=Depends(get_movie_reader),
    ):
        same_session = user_repo._session is movie_repo._session
        return {"same_session": same_session}

    app.include_router(test_router)
    try:
        resp = client.get("/test/uow/shared-session")
        assert resp.status_code == 200, resp.text
        assert resp.json()["same_session"] is True
    finally:
        app.router.routes[:] = [
            r
            for r in app.router.routes
            if getattr(r, "path", "") != "/test/uow/shared-session"
        ]
