"""Hallazgo 72: el favorito leído conserva su fecha de alta."""

from datetime import UTC, datetime
from uuid import uuid4

from src.watchlist.adapters.persistence.watchlist_models import FavoriteModel
from src.watchlist.adapters.persistence.watchlist_repository import (
    PostgresFavoriteRepository,
)


def test_el_favorito_leido_conserva_su_fecha_de_alta(session):
    user_id = str(uuid4())
    alta = datetime(2020, 1, 2, 3, 4, 5, tzinfo=UTC)
    session.add(FavoriteModel(user_id=user_id, media_id=str(uuid4()), created_at=alta))
    session.flush()
    session.expire_all()

    (favorite,) = PostgresFavoriteRepository(session).find_by_user(user_id)

    assert favorite.created_at.replace(tzinfo=UTC) == alta
