"""Guarda de arranque: impide operaciones DDL destructivas contra la BD de desarrollo/producción.

Se invoca al inicio de la app (server.py) y en los tests. Cualquier intento de
create_all/drop_all/execute(DDL) sobre la BD real lanza RuntimeError.
"""
import os
import logging
from sqlalchemy import event
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

_FORBIDDEN_DATABASES = {"cine_platform"}  # BD real de la app
_ALLOWED_SUFFIXES = ("_test", "_tests")
_ALLOWED_NAMES = {"cine_platform_test", "cine_test", "cine_tests"}


def _db_name_from_url(url: str) -> str:
    from sqlalchemy.engine import make_url
    return make_url(url).database or ""


def assert_safe_database(url: str | None) -> None:
    """Lanza si la URL apunta a la BD real de la aplicación."""
    if not url:
        raise RuntimeError("DATABASE_URL/TEST_DATABASE_URL no configurada")
    db = _db_name_from_url(url)
    if db in _FORBIDDEN_DATABASES:
        raise RuntimeError(
            f"OPERACIÓN BLOQUEADA: la base de datos '{db}' es la BD real de la "
            f"aplicación. Los tests deben usar TEST_DATABASE_URL apuntando a "
            f"una base desechable (sufijo _test, p.ej. cine_platform_test)."
        )
    if db not in _ALLOWED_NAMES and not db.endswith(_ALLOWED_SUFFIXES):
        logger.warning(
            "BD '%s' no coincide con patrón de BD de test (_test). "
            "Verifica TEST_DATABASE_URL.",
            db,
        )


def install_ddl_guard(engine: Engine, db_url: str) -> None:
    """Instala un listener que bloquea DDL destructivo en BD no-test.

    No impide DML (INSERT/UPDATE/DELETE) ni transacciones normales.
    Permite CREATE TEMP TABLE y CREATE TEMPORARY TABLE.
    """
    db = _db_name_from_url(db_url)
    if db in _FORBIDDEN_DATABASES:
        @event.listens_for(engine, "before_cursor_execute")
        def _block_ddl(conn, cursor, statement, params, context, executemany):
            stmt = statement.strip().upper()
            # Bloquear DDL destructivo, pero permitir tablas temporales
            if stmt.startswith(("CREATE ", "DROP ", "ALTER ", "TRUNCATE ")):
                if stmt.startswith("CREATE TEMP") or stmt.startswith("CREATE TEMPORARY"):
                    return  # Permitido
                raise RuntimeError(
                    f"DDL BLOQUEADO en BD real '{db}': {statement[:120]}"
                )
        logger.info("Guarda DDL instalada para BD real '%s'", db)
    else:
        logger.info("BD '%s' es de test: guarda DDL no instalada", db)


# Para uso en tests: valida antes de crear engine
def validate_test_database_url() -> str:
    """Valida TEST_DATABASE_URL o DATABASE_URL y devuelve la URL segura."""
    url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    assert_safe_database(url)
    return url
