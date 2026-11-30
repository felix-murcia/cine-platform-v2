"""El póster se sirve con ETag por versión, sin releer la imagen en un 304 (M-19)."""

import base64
from contextlib import contextmanager

from types import SimpleNamespace

import pytest
from src.catalog.adapters.incoming import catalog
from src.shared.adapters.incoming.auth_deps import get_current_user
from src.catalog.adapters.incoming.schemas import MovieUpdate
from src.catalog.application.use_cases.update_movie import UpdateMovieUseCase
from src.bootstrap.deps import get_uow
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.bootstrap.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event
from src.catalog.domain.models import Movie

IMAGE = b"imagen"
DATA_URL = "data:image/avif;base64," + base64.b64encode(IMAGE).decode()
CACHE = "public, no-cache"


@pytest.fixture
def client(session):
    app = FastAPI()
    app.include_router(catalog.router)
    app.dependency_overrides[get_uow] = lambda: SqlAlchemyUnitOfWork(session)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="u1")
    return TestClient(app)


def _save(session, poster):
    movie = PostgresMovieRepository(session).save(
        Movie(title="P", path="/m/p", filename="p.mkv", poster=poster)
    )
    session.expunge_all()
    return f"/catalog/movies/{movie.id}/poster", str(movie.id)


@contextmanager
def _sentencias(connection):
    vistas: list[str] = []

    def anotar(conn, cursor, statement, *args):
        vistas.append(statement)

    event.listen(connection, "before_cursor_execute", anotar)
    try:
        yield vistas
    finally:
        event.remove(connection, "before_cursor_execute", anotar)


def test_sirve_la_imagen_con_cabeceras_de_cache(client, session):
    url, _ = _save(session, DATA_URL)

    response = client.get(url)

    assert response.status_code == 200
    assert response.content == IMAGE
    assert response.headers["content-type"] == "image/avif"
    assert response.headers["cache-control"] == CACHE
    assert response.headers["etag"]


def test_304_con_cabeceras_y_sin_leer_la_imagen(client, session, connection):
    url, _ = _save(session, DATA_URL)
    etag = client.get(url).headers["etag"]
    session.expunge_all()

    with _sentencias(connection) as sentencias:
        response = client.get(url, headers={"If-None-Match": etag})

    assert response.status_code == 304
    assert response.headers["etag"] == etag
    assert response.headers["cache-control"] == CACHE
    assert "poster_image AS" not in " ".join(sentencias)


def test_el_etag_cambia_al_cambiar_el_poster(client, session):
    url, movie_id = _save(session, DATA_URL)
    etag = client.get(url).headers["etag"]
    repo = PostgresMovieRepository(session)
    movie = repo.get_by_id(movie_id)
    movie.poster = "data:image/png;base64," + base64.b64encode(b"otra").decode()
    repo.update(movie)
    session.expunge_all()

    response = client.get(url, headers={"If-None-Match": etag})

    assert response.status_code == 200
    assert response.content == b"otra"
    assert response.headers["content-type"] == "image/png"


@pytest.mark.parametrize(
    "poster", [None, "http://example.com/p.jpg", "data:image/avif;base64,%%%"]
)
def test_sin_imagen_incrustada_es_404(client, session, poster):
    url, _ = _save(session, poster)

    response = client.get(url)

    assert response.status_code == 404
    assert response.json()["detail"] == "Poster not found"


def test_un_poster_externo_no_se_sirve_los_posters_salen_de_la_bd(client, session):
    url, _ = _save(session, "https://example.com/p.jpg")

    response = client.get(url, follow_redirects=False)

    assert response.status_code == 404
    assert response.json()["detail"] == "Poster not found"


def test_pelicula_inexistente_es_404(client):
    response = client.get("/catalog/movies/no-existe/poster")

    assert response.status_code == 404
    assert response.json()["detail"] == "Movie not found"


@pytest.mark.parametrize(
    ("poster", "publicado"),
    [("https://externo.example/p.jpg", None), (DATA_URL, DATA_URL), (None, None)],
)
def test_la_ficha_no_publica_la_url_externa_del_poster(
    client, session, poster, publicado
):
    _, movie_id = _save(session, poster)

    assert client.get(f"/catalog/movies/{movie_id}").json()["poster"] == publicado


def test_editar_sin_enviar_el_poster_conserva_la_url_de_origen(session):
    repo = PostgresMovieRepository(session)
    _, movie_id = _save(session, "https://externo.example/p.jpg")

    UpdateMovieUseCase(repo, repo).execute(movie_id, MovieUpdate(title="Otro"))

    assert repo.get_by_id(movie_id).poster == "https://externo.example/p.jpg"
