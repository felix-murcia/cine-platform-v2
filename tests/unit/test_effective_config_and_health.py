"""Configuración efectiva y healthcheck (M-16)."""

from unittest.mock import MagicMock, Mock

import server
from adapters.config import session as db_session
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from src.shared import config


def test_el_pool_configurado_llega_al_engine(monkeypatch):
    monkeypatch.setattr(db_session, "_engine", None)
    monkeypatch.setattr(db_session, "_Session", None)
    monkeypatch.setattr(db_session, "DATABASE_URL", "postgresql://u:p@h/db")
    monkeypatch.setattr(db_session, "install_ddl_guard", Mock())
    monkeypatch.setattr(db_session, "sessionmaker", Mock())
    create = Mock()
    monkeypatch.setattr(db_session, "create_engine", create)

    db_session._init_engine()

    assert create.call_args.kwargs["pool_size"] == config.DB_POOL_SIZE
    assert create.call_args.kwargs["max_overflow"] == config.DB_MAX_OVERFLOW


def test_health_con_base_de_datos(monkeypatch):
    monkeypatch.setattr(server, "new_session", MagicMock())

    response = TestClient(server.app).get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_sin_base_de_datos_es_503(monkeypatch):
    session = MagicMock()
    session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("x"))
    monkeypatch.setattr(server, "new_session", Mock(return_value=session))

    response = TestClient(server.app).get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
    session.close.assert_called_once()
