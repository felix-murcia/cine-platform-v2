"""limit/offset opcionales y validados en historial, favoritos y trabajos (M-04)."""

from uuid import UUID
from datetime import datetime, timedelta, timezone

import pytest
from src.optimizer.adapters.incoming import optimizer
from src.optimizer.adapters.incoming import optimizer_history
from src.watchlist.adapters.incoming import watchlist
from src.shared.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)
from src.bootstrap.deps import get_uow
from src.bootstrap.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from src.watchlist.adapters.persistence.watchlist_repository import (
    PostgresFavoriteRepository,
    PostgresWatchHistoryRepository,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.watchlist.adapters.persistence.watchlist_models import FavoriteModel
from src.shared.kernel import MediaType
from src.user.domain.models import User
from src.watchlist.domain.models import WatchHistory

USER = "11111111-1111-1111-1111-111111111111"
START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def _media(n):
    return f"00000000-0000-0000-0000-00000000000{n}"


def test_historial_del_mas_reciente_al_mas_antiguo_y_por_paginas(session):
    repo = PostgresWatchHistoryRepository(session)
    for n in (2, 1, 3):
        repo.save(
            WatchHistory(
                user_id=USER,
                media_type=MediaType.MOVIE,
                media_id=_media(n),
                watch_date=START + timedelta(days=n),
            )
        )

    assert [h.media_id for h in repo.find_by_user(USER)] == [
        UUID(_media(3)),
        UUID(_media(2)),
        UUID(_media(1)),
    ]
    page = repo.find_by_user(USER, limit=1, offset=1)
    assert [h.media_id for h in page] == [UUID(_media(2))]


def test_favoritos_del_mas_reciente_al_mas_antiguo_y_por_paginas(session):
    for n in (2, 1, 3):
        session.add(
            FavoriteModel(
                user_id=USER,
                media_type="movie",
                media_id=_media(n),
                created_at=START + timedelta(days=n),
            )
        )
    session.flush()
    repo = PostgresFavoriteRepository(session)

    assert [f.media_id for f in repo.find_by_user(USER)] == [
        UUID(_media(3)),
        UUID(_media(2)),
        UUID(_media(1)),
    ]
    page = repo.find_by_user(USER, limit=2, offset=1)
    assert [f.media_id for f in page] == [UUID(_media(2)), UUID(_media(1))]


PATHS = [
    "/watchlist/history/me",
    "/watchlist/favorites/me",
    "/optimizer/jobs",
    "/optimization-history/",
]


@pytest.fixture
def client(session):
    app = FastAPI()
    for module in (watchlist, optimizer, optimizer_history):
        app.include_router(module.router)
    app.dependency_overrides = {
        get_uow: lambda: SqlAlchemyUnitOfWork(session),
        get_current_user: lambda: User(id=USER, email="u@test.c", username="u"),
        require_admin: lambda: None,
        require_csrf: lambda: None,
    }
    return TestClient(app)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_parametros_fuera_de_rango(client, path, query):
    assert client.get(f"{path}?{query}").status_code == 422


@pytest.mark.parametrize("path", PATHS)
def test_parametros_validos_u_omitidos(client, path):
    assert client.get(path).status_code == 200
    assert client.get(f"{path}?limit=100&offset=0").status_code == 200


@pytest.mark.parametrize(
    "path", ["/watchlist/history/me", "/watchlist/favorites/me"]
)
def test_el_endpoint_aplica_la_pagina(client, session, path):
    for n in (1, 2):
        PostgresWatchHistoryRepository(session).save(
            WatchHistory(
                user_id=USER, media_type=MediaType.MOVIE, media_id=_media(n)
            )
        )
        session.add(
            FavoriteModel(user_id=USER, media_type="movie", media_id=_media(n))
        )
    session.flush()

    assert len(client.get(path).json()) == 2
    assert len(client.get(f"{path}?limit=1").json()) == 1
