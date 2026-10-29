"""Fixtures de base de datos Postgres real para tests de integración.

Los tests de repositorio Postgres (catalog, comments, player, user, watchlist,
optimizer) usan DATABASE_URL (Postgres real) en lugar de SQLite in-memory, para
validar el esquema y el adaptador de salida contra el motor de produccion.

Se captura DATABASE_URL al importar este conftest: tests/e2e/conftest.py
sobreescribe os.environ["DATABASE_URL"] con SQLite durante la coleccion y no
debemos perder el valor real de Postgres.

El engine es de sesion (schema creado una vez). Cada test recibe una sesion
sobre un schema recien creado (create_all / drop_all por test) para aislamiento
total, dado que los repositorios llaman a session.commit() en escrituras.
"""
import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from infrastructure.database.models.base import Base

# Snapshot antes de que tests/e2e/conftest.py sobreescriba DATABASE_URL con
# SQLite durante la coleccion de pytest.
_TEST_DATABASE_URL = os.getenv("DATABASE_URL")


@pytest.fixture(scope="session")
def engine():
    url = _TEST_DATABASE_URL
    if not url or not url.startswith("postgresql"):
        raise RuntimeError(
            "DATABASE_URL debe apuntar a PostgreSQL real para los tests de "
            "integración (actual: %r)" % url,
        )
    eng = create_engine(url, pool_pre_ping=True)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(engine)
