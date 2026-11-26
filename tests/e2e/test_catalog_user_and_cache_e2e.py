"""C-08, A-04, A-05 y M-01: listados con usuario y caché de catálogo."""

import fnmatch
from unittest.mock import patch

import pytest
from adapters.config.session import new_session
from adapters.incoming.api.v1.catalog import get_current_user_optional
from adapters.outgoing.cache.redis_catalog_cache_adapter import (
    RedisCatalogCacheAdapter,
)
from infrastructure.database.models.movie import MovieModel
from infrastructure.database.models.progress import ProgressModel
from src.user.domain.models import User, UserRole

MOVIES = "/api/v1/catalog/movies"


class _RedisEnMemoria:
    def __init__(self):
        self.datos = {}

    def get(self, key):
        return self.datos.get(key)

    def set(self, key, value):
        self.datos[key] = value

    def setex(self, key, _ttl, value):
        self.datos[key] = value

    def scan_iter(self, match, count=None):
        return [k for k in self.datos if fnmatch.fnmatch(k, match)]

    def delete(self, *keys):
        for key in keys:
            self.datos.pop(key, None)


@pytest.fixture
def cache():
    adaptador = RedisCatalogCacheAdapter()
    adaptador._client = _RedisEnMemoria()
    adaptador._enabled = True
    with patch(
        "adapters.incoming.api.v1.catalog.catalog_cache", return_value=adaptador
    ):
        yield adaptador


def _como(client, user_id):
    user = None
    if user_id:
        user = User(
            id=user_id,
            email=f"{user_id}@test.c",
            username=user_id,
            role=UserRole.USER,
            is_active=True,
        )
    client.app.dependency_overrides[get_current_user_optional] = lambda: user


@pytest.fixture
def peliculas(client):
    session = new_session()
    vistas = MovieModel(title="Alfa", year=2001)
    otra = MovieModel(title="Beta", year=2002)
    session.add_all([vistas, otra])
    session.flush()
    session.add(
        ProgressModel(
            user_id="ana", media_type="movie", media_id=vistas.id, is_completed=True
        )
    )
    session.commit()
    session.close()
    yield
    client.app.dependency_overrides.pop(get_current_user_optional, None)


def _vistas(response, items=lambda body: body["items"]):
    return {m["title"]: m["is_watched"] for m in items(response.json())}


@pytest.mark.parametrize(
    "ruta", [MOVIES, f"{MOVIES}/recent", "/api/v1/catalog/series"]
)
def test_listados_responden_a_un_usuario_autenticado(
    client, cache, peliculas, ruta
):
    _como(client, "ana")

    assert client.get(ruta).status_code == 200
