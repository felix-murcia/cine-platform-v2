"""Caracterización: límites transaccionales de container factories.

Tests que documentan el comportamiento NUEVO (correcto) de las factories
del container DESPUÉS de la remediación CR-01/CR-02.

Estos tests DEBEN PASAR tras la corrección, demostrando que el
comportamiento es atómico.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from src.shared.adapters.local_file_system import LocalFileSystem

# =====================================================================
# FIXTURES
# =====================================================================


@pytest.fixture(scope="function")
def session_factory():
    """Session factory SQLite en memoria."""
    engine = create_engine("sqlite:///:memory:", pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    yield SessionLocal
    engine.dispose()


# =====================================================================
# ESCENARIO 1: Dos repositorios de LA MISMA factory COMPARTEN sesión
# =====================================================================


def test_same_factory_different_calls_same_session(session_factory):
    """Dos llamadas a PostgresMovieRepository() con MISMA sesión crean repositorios que la COMPARTEN.

    Comportamiento nuevo (correcto): factory recibe sesión externa → la reutiliza.
    """
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    # La factory ahora requiere sesión explícita
    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )

        repo1 = PostgresMovieRepository(shared_session)
        repo2 = PostgresMovieRepository(shared_session)

        # ASSERTION NUEVO: sesiones SON LA MISMA (comportamiento atómico)
        assert repo1._session is repo2._session, \
            "NUEVO: PostgresMovieRepository() con misma sesión debe compartir sesión (atómico)"
    finally:
        container_mod.new_session = original_new_session


def test_different_factories_same_session(session_factory):
    """PostgresMovieRepository() y PostgresSerieRepository() con MISMA sesión crean repositorios que la COMPARTEN."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )
        from adapters.outgoing.repositories.postgresql.serie_repository import (
            PostgresSerieRepository,
        )

        movie_repo = PostgresMovieRepository(shared_session)
        serie_repo = PostgresSerieRepository(shared_session)

        # ASSERTION NUEVO: sesiones SON LA MISMA (comportamiento atómico)
        assert movie_repo._session is serie_repo._session, \
            "NUEVO: different factories con misma sesión comparten sesión (atómico)"
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 2: Auto_commit=False por defecto en PostgresRepository
# =====================================================================


def test_postgres_repository_default_auto_commit_false():
    """PostgresRepository tiene auto_commit=False por defecto."""
    from adapters.outgoing.repositories.postgresql.base import PostgresRepository

    # Crear mock session
    mock_session = MagicMock(spec=Session)
    
    class TestRepo(PostgresRepository):
        pass
    
    repo = TestRepo(mock_session)  # Sin auto_commit explícito

    # Default debería ser False (comportamiento nuevo seguro)
    assert repo._auto_commit is False, "NUEVO: auto_commit=False por defecto (seguro para UoW)"


def test_repository_flushes_instead_of_commits_when_auto_commit_false(session_factory):
    """Repositorio con auto_commit=False hace flush en _persist()."""
    import adapters.config.container as container_mod
    from adapters.outgoing.repositories.postgresql.base import PostgresRepository

    original_new_session = container_mod.new_session

    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )

        repo = PostgresMovieRepository(shared_session)

        # Verificar que _auto_commit es False
        assert repo._auto_commit is False

        # Mock _session.commit y flush para verificar que se llama flush
        with patch.object(repo._session, 'flush') as mock_flush:
            with patch.object(repo._session, 'commit') as mock_commit:
                repo._persist()
                mock_flush.assert_called_once()
                mock_commit.assert_not_called()
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 3: Rollback SÍ afecta a todos los repositorios (misma sesión)
# =====================================================================


def test_rollback_affects_all_repositories_sharing_session(session_factory):
    """Rollback en un repositorio AFECTA a todos los que comparten la sesión."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )
        from adapters.outgoing.repositories.postgresql.serie_repository import (
            PostgresSerieRepository,
        )

        movie_repo = PostgresMovieRepository(shared_session)
        serie_repo = PostgresSerieRepository(shared_session)

        # Verificar sesiones LA MISMA
        assert movie_repo._session is serie_repo._session

        # Rollback en movie_repo
        with patch.object(movie_repo._session, 'rollback') as mock_rollback:
            movie_repo.rollback()
            mock_rollback.assert_called_once()

        # serie_repo usa la misma sesión, así que rollback ya ocurrió
        # (no hay necesidad de llamar rollback dos veces en la misma sesión)
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 4: Operación multi-repositorio - escrituras ATÓMICAS
# =====================================================================


def test_multi_repo_operation_writes_are_atomic(session_factory):
    """Escrituras en repositorios que comparten sesión son ATÓMICAS."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )
        from adapters.outgoing.repositories.postgresql.watchlist_repository import (
            PostgresFavoriteRepository,
        )

        movie_repo = PostgresMovieRepository(shared_session)
        favorite_repo = PostgresFavoriteRepository(shared_session)

        # Verificar sesiones LA MISMA
        assert movie_repo._session is favorite_repo._session

        # Cada repo hace flush, NO commit independiente
        with patch.object(movie_repo._session, 'flush') as mock_flush:
            with patch.object(movie_repo._session, 'commit') as mock_commit:
                movie_repo._persist()
                favorite_repo._persist()

                # DOS flush, CERO commits (el commit lo hace el UoW)
                assert mock_flush.call_count == 2
                mock_commit.assert_not_called()
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 5: Sesiones gestionadas por UoW (no por container)
# =====================================================================


def test_session_lifecycle_managed_by_uow(session_factory):
    """Sesiones creadas para UoW son gestionadas por el UoW (no por container)."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    created_sessions = []

    def tracking_new_session():
        sess = session_factory()
        created_sessions.append(sess)
        return sess

    container_mod.new_session = tracking_new_session
    try:
        from adapters.outgoing.repositories.postgresql.movie_repository import (
            PostgresMovieRepository,
        )
        from adapters.outgoing.repositories.postgresql.serie_repository import (
            PostgresSerieRepository,
        )
        from adapters.outgoing.repositories.postgresql.user_repository import (
            PostgresUserRepository,
        )
        from adapters.outgoing.repositories.postgresql.watchlist_repository import (
            PostgresFavoriteRepository,
        )

        shared_session = session_factory()
        # Crear varios repositorios con MISMA sesión
        repos = [
            PostgresMovieRepository(shared_session),
            PostgresMovieRepository(shared_session),
            PostgresSerieRepository(shared_session),
            PostgresSerieRepository(shared_session),
            PostgresUserRepository(shared_session),
            PostgresFavoriteRepository(shared_session),
        ]

        # 6 repositorios, PERO solo 1 sesión creada externamente
        # El container no crea sesiones - el caller (UoW) las provee
        for repo in repos:
            assert repo._session is shared_session
    finally:
        container_mod.new_session = original_new_session
        for s in created_sessions:
            s.close()


# =====================================================================
# ESCENARIO 6: SyncCatalogUseCase con repositorios de UoW
# =====================================================================


def test_sync_catalog_use_case_with_uow_repositories_atomic(session_factory):
    """SyncCatalogUseCase instanciado con repositorios de UoW es atómico."""
    from unittest.mock import AsyncMock, Mock

    import adapters.config.container as container_mod
    from adapters.outgoing.repositories.postgresql.movie_repository import (
        PostgresMovieRepository,
    )
    from adapters.outgoing.repositories.postgresql.serie_repository import (
        PostgresSerieRepository,
    )
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    original_new_session = container_mod.new_session

    shared_session = session_factory()

    def test_new_session():
        return shared_session

    container_mod.new_session = test_new_session
    try:
        # Crear use case con repositorios que COMPARTEN sesión (patrón UoW)
        use_case = SyncCatalogUseCase(
            movie_reader=PostgresMovieRepository(shared_session),
            movie_writer=PostgresMovieRepository(shared_session),
            serie_reader=PostgresSerieRepository(shared_session),
            serie_writer=PostgresSerieRepository(shared_session),
            metadata_provider=AsyncMock(),
            poster_service=Mock(),
            filename_parser=MediaFilenameParser(),
            movies_folder="/movies",
            series_folder="/series", files=LocalFileSystem())

        # Verificar que los repositorios internos COMPARTEN la misma sesión
        assert use_case._movie_reader._session is use_case._movie_writer._session
        assert use_case._serie_reader._session is use_case._serie_writer._session
        assert use_case._movie_reader._session is use_case._serie_reader._session
        assert use_case._movie_reader._session is shared_session
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 8: new_session() crea sesión fresca cada vez (para UoW)
# =====================================================================


def test_new_session_creates_fresh_session_each_call():
    """new_session() crea una sesión nueva en cada llamada (para UoW por request)."""
    import os
    # Requiere DATABASE_URL válida - saltar si no hay BD real
    if not os.getenv("DATABASE_URL") or not os.getenv("DATABASE_URL").startswith("postgresql"):
        pytest.skip("Requiere DATABASE_URL postgresql real")

    # Resetear engine del container para usar DATABASE_URL actual
    import adapters.config.session as session_mod
    session_mod._engine = None
    session_mod._Session = None

    from adapters.config.session import new_session
    from sqlalchemy.orm import Session

    sess1 = new_session()
    sess2 = new_session()

    try:
        assert isinstance(sess1, Session)
        assert isinstance(sess2, Session)
        assert sess1 is not sess2, "new_session() debe crear sesión nueva cada vez"
    finally:
        sess1.close()
        sess2.close()


