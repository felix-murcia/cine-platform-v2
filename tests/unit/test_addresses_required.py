"""ADR-032: sin la dirección en el entorno, el backend no arranca."""

import pytest

from src.shared import config


def test_con_todas_las_direcciones_no_falla():
    config.validate_addresses()


def test_nombra_todas_las_variables_que_faltan(monkeypatch):
    monkeypatch.setattr(config, "REDIS_URL", "")
    monkeypatch.setattr(config, "IMDB_ORIGIN", "")

    with pytest.raises(ValueError, match="REDIS_URL, IMDB_ORIGIN"):
        config.validate_addresses()
