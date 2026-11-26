"""Integración PostgreSQL: ownership transaccional del Unit of Work (BLOQUE B).

Verifica con PostgreSQL real que los repositorios usados a través de
SqlAlchemyUnitOfWork no confirman de forma autónoma y que commit/rollback
del UoW controla atomicidad de operaciones encadenadas.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
)
from adapters.outgoing.repositories.postgresql.unit_of_work import SqlAlchemyUnitOfWork
from adapters.outgoing.repositories.postgresql.user_repository import (
    PostgresUserRepository,
)
from infrastructure.database.models.movie import MovieModel
from infrastructure.database.models.user import UserModel
from infrastructure.database.models.watchlist import FavoriteModel
from sqlalchemy.orm import sessionmaker
from src.catalog.domain.models import Movie
from src.user.domain.models import User, UserRole
from src.watchlist.domain.models import Favorite, MediaType

pytestmark = pytest.mark.integration


def _new_user(email_prefix: str = "uow-tx") -> User:
    token = uuid4().hex[:10]
    return User(
        id=str(uuid4()),
        email=f"{email_prefix}-{token}@example.com",
        username=f"{email_prefix}_{token}",
        role=UserRole.USER,
        is_active=True,
    )


def _new_movie(title_prefix: str = "UoW Movie") -> Movie:
    token = uuid4().hex[:10]
    return Movie(
        id=None,
        title=f"{title_prefix} {token}",
        filename=f"{title_prefix.lower().replace(' ', '-')}-{token}.mp4",
        path=f"/movies/uow/{token}.mp4",
        metadata_source="local",
    )


def test_uow_commit_persists_chained_operations_postgres(session_with_commit):
    """Commit del UoW persiste operaciones encadenadas en repos distintos."""
    user = _new_user()
    movie = _new_movie()
    uow = SqlAlchemyUnitOfWork(session_with_commit)

    saved_user = uow.users.save(user)
    saved_movie = uow.movies.save(movie)
    uow.favorites.save(
        Favorite(
            user_id=str(saved_user.id),
            media_type=MediaType.MOVIE,
            media_id=str(saved_movie.id),
        )
    )
    uow.commit()

    Session = sessionmaker(bind=session_with_commit.get_bind().engine)
    verify = Session()
    try:
        assert (
            verify.query(UserModel).filter(UserModel.email == saved_user.email).first()
            is not None
        )
        assert (
            verify.query(MovieModel)
            .filter(MovieModel.filename == saved_movie.filename)
            .first()
            is not None
        )
        assert (
            verify.query(FavoriteModel)
            .filter(FavoriteModel.user_id == str(saved_user.id))
            .filter(FavoriteModel.media_id == str(saved_movie.id))
            .first()
            is not None
        )
    finally:
        verify.close()


def test_uow_rollback_discards_uncommitted_changes_postgres(session_with_commit):
    """Rollback del UoW descarta cambios no confirmados."""
    user = _new_user("uow-rb")
    movie = _new_movie("UoW Rollback")
    uow = SqlAlchemyUnitOfWork(session_with_commit)

    saved_user = uow.users.save(user)
    saved_movie = uow.movies.save(movie)
    uow.flush()
    assert (
        session_with_commit.query(UserModel)
        .filter(UserModel.email == saved_user.email)
        .first()
        is not None
    )
    assert (
        session_with_commit.query(MovieModel)
        .filter(MovieModel.filename == saved_movie.filename)
        .first()
        is not None
    )

    uow.rollback()

    Session = sessionmaker(bind=session_with_commit.get_bind().engine)
    verify = Session()
    try:
        assert (
            verify.query(UserModel).filter(UserModel.email == saved_user.email).first()
            is None
        )
        assert (
            verify.query(MovieModel)
            .filter(MovieModel.filename == saved_movie.filename)
            .first()
            is None
        )
    finally:
        verify.close()


def test_repository_standalone_auto_commit_preserves_immediate_persistence(
    session_with_commit,
):
    """Modo standalone (auto_commit=True) mantiene persistencia inmediata."""
    user = _new_user("standalone")
    repo = PostgresUserRepository(session_with_commit, auto_commit=True)
    saved = repo.save(user)

    Session = sessionmaker(bind=session_with_commit.get_bind().engine)
    verify = Session()
    try:
        assert (
            verify.query(UserModel).filter(UserModel.email == saved.email).first()
            is not None
        )
    finally:
        verify.close()


def test_uow_mode_repository_does_not_autocommit_without_uow_commit(
    session_with_commit,
):
    """Repositorio en modo UoW no confirma autónomamente sin commit del UoW."""
    user = _new_user("no-auto")
    uow = SqlAlchemyUnitOfWork(session_with_commit)
    saved = uow.users.save(user)
    uow.flush()

    # Visible en sesión actual tras flush, pero no persistido sin commit del UoW.
    assert (
        session_with_commit.query(UserModel)
        .filter(UserModel.email == saved.email)
        .first()
        is not None
    )
    Session = sessionmaker(bind=session_with_commit.get_bind().engine)
    verify = Session()
    try:
        assert (
            verify.query(UserModel).filter(UserModel.email == saved.email).first()
            is None
        )
    finally:
        verify.close()

    # Limpieza explícita de la sesión del test para no dejar transacción abierta.
    uow.rollback()


def test_movie_repository_uow_mode_flushes_without_autonomous_commit(
    session_with_commit,
):
    """Escritura de catálogo en modo UoW requiere commit del UoW."""
    movie = _new_movie("No Auto Commit")
    movie_repo = PostgresMovieRepository(session_with_commit, auto_commit=False)
    saved = movie_repo.save(movie)

    Session = sessionmaker(bind=session_with_commit.get_bind().engine)
    verify = Session()
    try:
        assert (
            verify.query(MovieModel)
            .filter(MovieModel.filename == saved.filename)
            .first()
            is None
        )
    finally:
        verify.close()

    session_with_commit.commit()
    verify2 = Session()
    try:
        assert (
            verify2.query(MovieModel)
            .filter(MovieModel.filename == saved.filename)
            .first()
            is not None
        )
    finally:
        verify2.close()
