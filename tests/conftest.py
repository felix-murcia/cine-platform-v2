"""Fixtures de base de datos Postgres real para tests de integración.

Los tests de repositorio Postgres (catalog, comments, player, user, watchlist,
optimizer) usan DATABASE_URL (Postgres real) en lugar de SQLite in-memory, para
validar el esquema y el adaptador de salida contra el motor de produccion.

Se captura DATABASE_URL al importar este conftest: tests/e2e/conftest.py
sobreescribe os.environ["DATABASE_URL"] con SQLite durante la coleccion y no
debemos perder el valor real de Postgres.

Modelo de transaccion: el schema se crea UNA VEZ por suite (en el fixture
engine, scope session). Cada test recibe su propia conexion con una
transaccion abierta; al final se hace rollback y se cierra la conexion. Nada
de create_all/drop_all por test. Esto hace la suite rapida y robusta (el
rollback se ejecuta incluso si el test falla).

El fixture `session` esta ligado a `connection` (no a engine), para que el
rollback de la transaccion externa cubra todas las operaciones de la sesion.

Los tests NO deben hacer session.commit() con este fixture: el commit cierra
la transaccion externa y el rollback deja de tener efecto. Si un test
necesita commit() real (p. ej. para probar persistencia entre sesiones),
usa session_with_commit, que tiene su propia conexion y limpia explicitamente
al final.
"""
import os

import sqlalchemy as sa
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from infrastructure.database.models.base import Base

# Snapshot antes de que tests/e2e/conftest.py sobreescriba DATABASE_URL con
# SQLite durante la coleccion de pytest.
_TEST_DATABASE_URL = os.getenv("DATABASE_URL")


@pytest.fixture(scope="session")
def engine():
    """Engine de la suite. El schema se crea una vez y se destruye al final."""
    url = _TEST_DATABASE_URL
    if not url or not url.startswith("postgresql"):
        raise RuntimeError(
            "DATABASE_URL debe apuntar a PostgreSQL real para los tests de "
            "integracion (actual: %r)" % url,
        )
    eng = create_engine(url, pool_pre_ping=True)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def connection(engine):
    """Una conexion con transaccion abierta por test. Rollback al final."""
    conn = engine.connect()
    transaction = conn.begin()
    try:
        yield conn
    finally:
        transaction.rollback()
        conn.close()


@pytest.fixture
def session(connection):
    """Sesion ligada a connection (scope function). Rollback al final del test.

    No hacer session.commit(): cierra la transaccion externa y el rollback
    deja de revertir cambios.
    """
    Session = sessionmaker(bind=connection)
    sess = Session()
    try:
        yield sess
    finally:
        sess.close()


@pytest.fixture
def session_with_commit(engine):
    """Sesion con conexion propia que permite session.commit().

    Para tests que necesitan persistencia real entre sesiones (p. ej. test
    de carrera con dos sesiones independientes). Limpia explicitamente los
    datos al final para no contaminar otros tests.
    """
    conn = engine.connect()
    Session = sessionmaker(bind=conn)
    sess = Session()
    try:
        yield sess
    finally:
        sess.close()
        conn.close()
        # Limpiar datos para no contaminar otros tests (DELETE en orden
        # inverso de dependencias para respetar FKs).
        cleanup_conn = engine.connect()
        cleanup_sess = sessionmaker(bind=cleanup_conn)()
        try:
            for table in reversed(Base.metadata.sorted_tables):
                cleanup_sess.execute(sa.delete(table))
            cleanup_sess.commit()
        finally:
            cleanup_sess.close()
            cleanup_conn.close()
