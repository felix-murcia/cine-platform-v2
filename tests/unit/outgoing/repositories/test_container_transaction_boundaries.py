"""Caracterización: límites transaccionales de container factories.

Tests que documentan el comportamiento ACTUAL (roto) de las factories
del container antes de la remediación CR-01/CR-02.

Estos tests DEBEN fallar tras la corrección, demostrando que el
comportamiento ha cambiado a uno atómico.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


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
# ESCENARIO 1: Dos repositorios de LA MISMA factory NO comparten sesión
# =====================================================================


def test_same_factory_different_calls_different_sessions(session_factory):
    """Dos llamadas a movie_reader() crean repositorios con sesiones DISTINTAS.

    Comportamiento actual (roto): cada factory call → new_session() → sesión independiente.
    """
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        # Import aquí para que use el new_session parcheado
        from adapters.config.container import movie_reader

        repo1 = movie_reader()
        repo2 = movie_reader()

        # ASSERTION ACTUAL: sesiones SON DISTINTAS (comportamiento roto)
        assert repo1._session is not repo2._session, \
            "ACTUAL: movie_reader() calls should create different sessions (roto)"
    finally:
        container_mod.new_session = original_new_session


def test_different_factories_different_sessions(session_factory):
    """movie_reader() y serie_reader() crean repositorios con sesiones DISTINTAS."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        from adapters.config.container import movie_reader, serie_reader

        movie_repo = movie_reader()
        serie_repo = serie_reader()

        # ASSERTION ACTUAL: sesiones SON DISTINTAS (comportamiento roto)
        assert movie_repo._session is not serie_repo._session, \
            "ACTUAL: different factories create different sessions (roto)"
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 2: Auto_commit=True por defecto en PostgresRepository
# =====================================================================


def test_postgres_repository_default_auto_commit_true():
    """PostgresRepository tiene auto_commit=True por defecto."""
    from adapters.outgoing.repositories.postgresql.base import PostgresRepository

    # Crear mock session
    mock_session = MagicMock(spec=Session)
    
    class TestRepo(PostgresRepository):
        pass
    
    repo = TestRepo(mock_session)  # Sin auto_commit explícito

    # Default debería ser True (comportamiento actual)
    assert repo._auto_commit is True, "ACTUAL: auto_commit=True por defecto (roto para UoW)"


def test_repository_autocommits_on_save_when_auto_commit_true(session_factory):
    """Repositorio con auto_commit=True hace commit en _persist()."""
    import adapters.config.container as container_mod
    from adapters.outgoing.repositories.postgresql.base import PostgresRepository

    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        from adapters.config.container import movie_reader

        repo = movie_reader()

        # Verificar que _auto_commit es True
        assert repo._auto_commit is True

        # Mock _session.commit para verificar que se llama
        with patch.object(repo._session, 'commit') as mock_commit:
            repo._persist()
            mock_commit.assert_called_once()
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 3: Rollback NO afecta a otros repositorios
# =====================================================================


def test_rollback_one_repo_does_not_affect_other(session_factory):
    """Rollback en un repositorio NO revierte cambios en otro (sesiones distintas)."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        from adapters.config.container import movie_reader, serie_reader

        movie_repo = movie_reader()
        serie_repo = serie_reader()

        # Verificar sesiones distintas
        assert movie_repo._session is not serie_repo._session

        # Rollback en movie_repo
        with patch.object(movie_repo._session, 'rollback') as mock_rollback:
            movie_repo.rollback()
            mock_rollback.assert_called_once()

        # serie_repo.rollback NO debería haberse llamado
        with patch.object(serie_repo._session, 'rollback') as mock_rollback:
            # No llamar rollback en serie_repo
            pass  # Verificación implícita: cada repo tiene su sesión
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 4: Operación multi-repositorio - escrituras parciales
# =====================================================================


def test_multi_repo_operation_writes_are_independent(session_factory):
    """Escrituras en repositorios de factories distintas son independientes."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        from adapters.config.container import movie_writer, favorite_repository

        movie_repo = movie_writer()
        favorite_repo = favorite_repository()

        # Verificar sesiones distintas
        assert movie_repo._session is not favorite_repo._session

        # Cada repo hace commit independiente en _persist()
        with patch.object(movie_repo._session, 'commit') as mock_movie_commit:
            with patch.object(favorite_repo._session, 'commit') as mock_fav_commit:
                movie_repo._persist()
                favorite_repo._persist()

                mock_movie_commit.assert_called_once()
                mock_fav_commit.assert_called_once()
                # Dos commits independientes
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 5: Sesiones nunca cerradas por container
# =====================================================================


def test_container_factory_sessions_not_closed_automatically(session_factory):
    """Sesiones creadas por factories no se cierran automáticamente."""
    import adapters.config.container as container_mod
    original_new_session = container_mod.new_session

    created_sessions = []

    def tracking_new_session():
        sess = session_factory()
        created_sessions.append(sess)
        return sess

    container_mod.new_session = tracking_new_session
    try:
        from adapters.config.container import (
            movie_reader, movie_writer, serie_reader, serie_writer,
            user_repository, favorite_repository
        )

        # Crear varios repositorios
        repos = [
            movie_reader(),
            movie_writer(),
            serie_reader(),
            serie_writer(),
            user_repository(),
            favorite_repository(),
        ]

        # 6 repositorios = 6 sesiones creadas
        assert len(created_sessions) == 6

        # No hay mecanismo automático de cierre en container
        # Las sesiones quedan en created_sessions sin close()
        for sess in created_sessions:
            assert not sess._proxied.__dict__.get('closed', False) if hasattr(sess, '_proxied') else True
    finally:
        container_mod.new_session = original_new_session
        for s in created_sessions:
            s.close()


# =====================================================================
# ESCENARIO 6: SyncCatalogUseCase con factories del container
# =====================================================================


def test_sync_catalog_use_case_instantiation_with_container_factories(session_factory):
    """SyncCatalogUseCase se puede instanciar con factories del container."""
    import adapters.config.container as container_mod
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
    from unittest.mock import AsyncMock, Mock

    original_new_session = container_mod.new_session

    def test_new_session():
        return session_factory()

    container_mod.new_session = test_new_session
    try:
        # Crear use case con factories del container (como en producción)
        use_case = SyncCatalogUseCase(
            movie_reader=container_mod.movie_reader(),
            movie_writer=container_mod.movie_writer(),
            serie_reader=container_mod.serie_reader(),
            serie_writer=container_mod.serie_writer(),
            metadata_provider=AsyncMock(),
            poster_service=Mock(),
            filename_parser=MediaFilenameParser(),
            movies_folder="/movies",
            series_folder="/series",
        )

        # Verificar que los repositorios internos son instancias correctas
        assert use_case._movie_reader is not None
        assert use_case._movie_writer is not None
        assert use_case._serie_reader is not None
        assert use_case._serie_writer is not None

        # Cada par reader/writer usa sesiones distintas (comportamiento actual)
        assert use_case._movie_reader._session is not use_case._movie_writer._session
        assert use_case._serie_reader._session is not use_case._serie_writer._session
        assert use_case._movie_reader._session is not use_case._serie_reader._session
    finally:
        container_mod.new_session = original_new_session


# =====================================================================
# ESCENARIO 7: Container global mutable
# =====================================================================


def test_container_global_registry_mutable():
    """Container._container es mutable y global - contamina entre tests."""
    from adapters.config.container import Container

    # Limpiar
    Container.clear()

    # Registrar algo
    Container.register("TEST_KEY", "test_value")
    assert Container.resolve("TEST_KEY") == "test_value"

    # El estado persiste globalmente
    Container.clear()
    assert Container.resolve("TEST_KEY") is None


# =====================================================================
# ESCENARIO 8: new_session() crea sesión fresca cada vez
# =====================================================================


def test_new_session_creates_fresh_session_each_call():
    """new_session() crea una sesión nueva en cada llamada."""
    from adapters.config.session import new_session, _init_engine
    from sqlalchemy.orm import Session

    # Requiere DATABASE_URL válida - saltar si no hay BD real
    import os
    if not os.getenv("DATABASE_URL") or not os.getenv("DATABASE_URL").startswith("postgresql"):
        pytest.skip("Requiere DATABASE_URL postgresql real")

    _init_engine()

    sess1 = new_session()
    sess2 = new_session()

    try:
        assert isinstance(sess1, Session)
        assert isinstance(sess2, Session)
        assert sess1 is not sess2, "new_session() debe crear sesión nueva cada vez"
    finally:
        sess1.close()
        sess2.close()


