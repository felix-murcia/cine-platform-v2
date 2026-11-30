"""C-08, A-04, A-05 y M-01: listados con usuario y caché de catálogo."""

import fnmatch
from unittest.mock import patch

import pytest
from src.bootstrap.session import new_session
from src.catalog.adapters.outgoing.redis_catalog_cache_adapter import (
    RedisCatalogCacheAdapter,
)
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.player.adapters.persistence.progress_model import ProgressModel
from src.shared.adapters.incoming.auth_deps import get_current_user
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
        "src.catalog.adapters.incoming.catalog.catalog_cache", return_value=adaptador
    ):
        yield adaptador


def _usuario(user_id):
    return User(
        id=user_id,
        email=f"{user_id}@test.c",
        username=user_id,
        role=UserRole.USER,
        is_active=True,
    )


def _como(client, user_id):
    user = _usuario(user_id)
    client.app.dependency_overrides[get_current_user] = lambda: user


@pytest.fixture
def peliculas(client, request):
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
    # "luis" no ha visto nada; no sustituye a la sesión de administrador.
    if "sesion_admin" not in request.fixturenames:
        _como(client, "luis")
    yield
    client.app.dependency_overrides.pop(get_current_user, None)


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


def test_la_cache_de_listado_no_comparte_vistos_entre_usuarios(
    client, cache, peliculas
):
    _como(client, "ana")
    assert _vistas(client.get(MOVIES)) == {"Alfa": True, "Beta": False}
    assert cache._client.datos

    _como(client, "luis")
    assert _vistas(client.get(MOVIES)) == {"Alfa": False, "Beta": False}

    _como(client, "ana")
    assert _vistas(client.get(MOVIES)) == {"Alfa": True, "Beta": False}


def test_la_cache_de_recientes_no_comparte_vistos_entre_usuarios(
    client, cache, peliculas
):
    recientes = f"{MOVIES}/recent"
    _como(client, "luis")
    client.get(recientes)
    assert cache._client.datos

    _como(client, "ana")

    assert _vistas(client.get(recientes), items=lambda body: body)["Alfa"] is True


def test_la_cache_distingue_el_orden(client, cache, peliculas):
    asc = client.get(f"{MOVIES}?sort=title&dir=asc").json()["items"]
    desc = client.get(f"{MOVIES}?sort=title&dir=desc").json()["items"]

    assert [m["title"] for m in asc] == ["Alfa", "Beta"]
    assert [m["title"] for m in desc] == ["Beta", "Alfa"]


@pytest.mark.usefixtures("sesion_admin")
def test_la_cache_se_invalida_despues_del_commit(client, cache, peliculas):
    visible_al_invalidar = []

    def _comprobar():
        session = new_session()
        visible_al_invalidar.append(
            session.query(MovieModel).filter_by(title="Gamma").count()
        )
        session.close()

    with patch.object(cache, "invalidate_all", side_effect=_comprobar):
        response = client.post(MOVIES, json={"title": "Gamma"})

    assert response.status_code == 201, response.text
    assert visible_al_invalidar == [1]


def test_las_agrupaciones_por_genero_se_guardan_en_cache(client, cache, peliculas):
    assert client.get(f"{MOVIES}/by-genre").status_code == 200
    assert client.get("/api/v1/catalog/series/by-genre").status_code == 200

    assert len(cache._client.datos) == 2
