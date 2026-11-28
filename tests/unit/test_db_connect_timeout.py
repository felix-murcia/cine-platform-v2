"""Hallazgo 73: conectar con una base que no responde no se queda colgado."""

from unittest.mock import patch

import pytest
from src.bootstrap import session as db_session


@pytest.mark.parametrize(
    "url,connect_args",
    [("postgresql://u:p@db/x", {"connect_timeout": 5}), ("sqlite://", None)],
)
def test_el_motor_limita_la_espera_de_conexion(monkeypatch, url, connect_args):
    monkeypatch.setattr(db_session, "DATABASE_URL", url)
    monkeypatch.setattr(db_session, "_engine", None)
    monkeypatch.setattr(db_session, "_Session", None)

    with (
        patch.object(db_session, "create_engine") as create_engine,
        patch.object(db_session, "install_ddl_guard"),
    ):
        db_session._init_engine()

    assert create_engine.call_args.kwargs.get("connect_args") == connect_args
