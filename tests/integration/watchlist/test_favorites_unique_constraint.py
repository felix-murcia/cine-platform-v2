"""Tests de integracion - unicidad de favoritos bajo concurrencia (R-001).

Verifica que el esquema impide filas duplicadas de
``(user_id, media_type, media_id)`` y que el adaptador traduce la violacion
del constraint a una excepcion de dominio, para que la ruta responda 409 y
no 500.
"""
from uuid import UUID

import pytest
import sqlalchemy as sa
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.watchlist_repository import (
    PostgresFavoriteRepository,
)
from src.watchlist.domain.exceptions import FavoriteAlreadyExistsException
from src.watchlist.domain.models import Favorite, MediaType

UID = UUID("11111111-1111-1111-1111-111111111111")
MID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


def _favorite() -> Favorite:
    return Favorite(user_id=str(UID), media_type=MediaType.MOVIE, media_id=str(MID))


def test_schema_has_unique_constraint(session):
    """El esquema declara el unique que impide duplicados."""
    constraints = sa.inspect(session.get_bind()).get_unique_constraints("favorites")
    names = {c["name"] for c in constraints}
    assert "uq_favorites_user_media" in names


def test_duplicate_save_raises_domain_exception(session):
    """Guardar dos veces el mismo favorito no inserta una segunda fila."""
    repo = PostgresFavoriteRepository(session)
    repo.save(_favorite())

    with pytest.raises(FavoriteAlreadyExistsException):
        repo.save(_favorite())

    assert len(repo.find_by_user(str(UID))) == 1


def test_session_is_usable_after_duplicate(session):
    """La violacion del unique no deja la sesion en estado abortado."""
    repo = PostgresFavoriteRepository(session)
    repo.save(_favorite())

    with pytest.raises(FavoriteAlreadyExistsException):
        repo.save(_favorite())

    other = Favorite(
        user_id=str(UID),
        media_type=MediaType.MOVIE,
        media_id="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
    )
    repo.save(other)
    assert len(repo.find_by_user(str(UID))) == 2


def test_two_sessions_racing_insert_only_one_row(session_with_commit, engine):
    """Dos peticiones que pasan `is_favorite` a la vez: una fila, un 409."""
    # `session_with_commit` garantiza que las tablas existen (create_all del
    # fixture engine, scope session) y permite commit() real para que la
    # segunda sesion vea los datos persistidos.
    first_repo = PostgresFavoriteRepository(session_with_commit)

    # Segunda sesion sobre el mismo engine, transaccion independiente.
    Session = sessionmaker(bind=engine)
    second = Session()
    try:
        second_repo = PostgresFavoriteRepository(second)

        # Ambas comprueban antes de insertar, como hace AddFavoriteUseCase.
        assert first_repo.is_favorite(str(UID), MediaType.MOVIE, str(MID)) is False
        assert second_repo.is_favorite(str(UID), MediaType.MOVIE, str(MID)) is False

        first_repo.save(_favorite())
        session_with_commit.commit()

        with pytest.raises(FavoriteAlreadyExistsException):
            second_repo.save(_favorite())
        second.rollback()
    finally:
        second.close()

    check = Session()
    try:
        assert len(PostgresFavoriteRepository(check).find_by_user(str(UID))) == 1
    finally:
        check.close()
