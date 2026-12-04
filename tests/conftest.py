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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker


# La suite es desarrollo explicito: no exige secretos reales (A-24).
os.environ.setdefault("APP_ENV", "development")

# La suite nunca usa un Redis real: la caché de listados persistiría datos de
# test (en CI o en el Redis de desarrollo) y los tests se contaminarían entre sí.
os.environ["REDIS_URL"] = "redis://127.0.0.1:1/0"

# Set CORS_ALLOWED_ORIGINS early so validate_cors_config() doesn't fail
# when server module is imported during test collection.
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:3000")

# Direcciones obligatorias (ADR-032): valores locales que ningún test contacta.
for _name in (
    "OAUTH2_URL",
    "PUBLIC_OAUTH2_URL",
    "OAUTH2_REDIRECT_URI",
    "PUBLIC_FRONTEND_URL",
    "FFMPEG_API_URL",
    "IMDB_GRAPHQL_URL",
    "IMDB_ORIGIN",
    "OPENSUBTITLES_API_URL",
    "TMDB_API_URL",
    "TMDB_IMAGE_URL",
    "TRAILER_WATCH_URL",
):
    os.environ.setdefault(_name, "http://localhost:1")
os.environ.setdefault(
    "IMDB_SUGGESTIONS_URL", "http://localhost:1/suggests/{letter}/{title}.json"
)

# Snapshot antes de que tests/e2e/conftest.py sobreescriba DATABASE_URL con
# SQLite durante la coleccion de pytest.
# TEST_DATABASE_URL tiene prioridad: permite apuntar a una base desechable sin
# tocar DATABASE_URL (la base de desarrollo/produccion de la aplicacion).
_TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")

# La aplicacion nunca usa su base real durante los tests: se fija antes de
# importar codigo del proyecto, y load_dotenv no sobreescribe esta variable.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from src.shared.persistence.base import Base  # noqa: E402


@compiles(JSONB, "sqlite")
def _compile_jsonb_en_sqlite(element, compiler, **kw):
    """SQLAlchemy 2.0 no sabe crear columnas JSONB en SQLite (solo tests)."""
    return "JSON"


# Nombres de base permitidos para crear/destruir esquema. La suite hace
# create_all/drop_all, asi que jamas debe ejecutarse contra la base de la app.
_SAFE_TEST_DB_NAMES = {"cine_platform_test", "cine_test", "cine_tests"}
_SAFE_TEST_DB_SUFFIXES = ("_test", "_tests")


def _assert_safe_test_database(url: str | None) -> str:
    """Valida que la URL apunta a una base de datos desechable.

    Evita el incidente de borrar el esquema de desarrollo/produccion cuando
    DATABASE_URL apunta a la base real de la aplicacion.
    """
    if not url or not url.startswith("postgresql"):
        raise RuntimeError(
            "TEST_DATABASE_URL (o DATABASE_URL) debe apuntar a PostgreSQL real "
            "para los tests de integracion (actual: %r)" % url,
        )

    database = sa.engine.make_url(url).database or ""
    if database not in _SAFE_TEST_DB_NAMES and not database.endswith(
        _SAFE_TEST_DB_SUFFIXES
    ):
        raise RuntimeError(
            "Negativa a crear/destruir esquema en una base de datos no-test: "
            "%r. Define TEST_DATABASE_URL apuntando a una base desechable "
            "(nombre terminado en _test, p. ej. cine_platform_test)." % database,
        )
    return url


@pytest.fixture(scope="session")
def engine():
    """Engine de la suite. El schema se crea una vez y se destruye al final."""
    url = _assert_safe_test_database(_TEST_DATABASE_URL)
    eng = create_engine(url, pool_pre_ping=True)
    with eng.begin() as conn:
        conn.execute(sa.text("CREATE EXTENSION IF NOT EXISTS unaccent"))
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


@pytest.fixture
def sesion_admin():
    """Identidad de administrador para tests de comportamiento de rutas protegidas.

    Solo sustituye al usuario autenticado (en la app real y en apps montadas
    con un router suelto); require_admin y require_csrf siguen activos.
    """
    from unittest.mock import patch

    from src.shared.adapters.incoming import auth_deps
    from src.search.adapters.incoming import search
    from fastapi import FastAPI
    from src.user.domain.models import User, UserRole

    admin = User(
        id="55555555-5555-5555-5555-555555555555",
        email="admin@test.c",
        username="admin",
        role=UserRole.ADMIN,
        roles=["ROLE_ADMIN"],
        is_active=True,
    )
    overrides = {
        auth_deps.get_current_user: lambda: admin,
        search.require_admin_for_torrents: lambda: None,
    }
    original = FastAPI.__call__

    async def con_sesion(app, scope, receive, send):
        anadidos = [k for k in overrides if k not in app.dependency_overrides]
        app.dependency_overrides.update({k: overrides[k] for k in anadidos})
        try:
            await original(app, scope, receive, send)
        finally:
            for k in anadidos:
                app.dependency_overrides.pop(k, None)

    with patch.object(FastAPI, "__call__", con_sesion):
        yield admin
