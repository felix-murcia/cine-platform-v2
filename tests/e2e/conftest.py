"""Configuración y fixtures para los tests E2E de la API.

Fuerza el contenedor DI a usar una base de datos SQLite (archivo temporal)
fresca por test, de modo que las rutas de FastAPI puedan probarse sin
PostgreSQL y se compartan entre hilos (TestClient usa un hilo separado).

También overrride las dependencias globales de adapters de búsqueda y descarga para mockearlas,
para que las integraciones puedan probarse sin servidores externos.
"""
import os
import tempfile
from unittest.mock import MagicMock, patch

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import adapters.config.container as container_module  # noqa: E402
from adapters.config.container import Container  # noqa: E402
from infrastructure.database.models.base import Base  # noqa: E402
import infrastructure.database.models  # noqa: F401  (registra modelos)

from server import app  # noqa: E402


@pytest.fixture
def mock_prowlarr_indexer():
    with patch("adapters.incoming.api.v1.deps.prowlarr_indexer") as mock:
        yield mock


@pytest.fixture
def mock_jackett_indexer():
    with patch("adapters.incoming.api.v1.deps.jackett_indexer") as mock:
        yield mock


@pytest.fixture
def mock_torrent_client():
    with patch("adapters.incoming.api.v1.deps.torrent_client") as mock:
        yield mock


@pytest.fixture
def mock_metadata_provider():
    with patch("adapters.incoming.api.v1.deps.metadata_provider") as mock:
        yield mock


@pytest.fixture
def client():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_url = f"sqlite:///{db_path}"

    container_module._engine = None
    container_module._Session = None
    engine = create_engine(db_url, pool_pre_ping=True, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    container_module._engine = engine
    container_module._Session = Session
    Base.metadata.create_all(engine)
    yield TestClient(app)
    Base.metadata.drop_all(engine)
    engine.dispose()
    os.unlink(db_path)
    Container.clear()


@pytest.fixture
def admin_client(client):
    """TestClient con get_current_user sobreescrito para devolver un admin."""
    from adapters.incoming.api.v1 import auth_deps
    from src.user.domain.models import User, UserRole

    admin = User(
        id="admin-1",
        email="admin@test.c",
        username="admin",
        role=UserRole.ADMIN,
        roles=["ROLE_ADMIN"],
        is_active=True,
    )
    app.dependency_overrides[auth_deps.get_current_user] = lambda: admin
    yield client
    app.dependency_overrides.clear()
