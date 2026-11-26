"""Los listados no leen el póster incrustado en base64 (A-15)."""

from contextlib import contextmanager

import pytest
from adapters.incoming.api.v1.catalog import _movie_list_out, _movie_out
from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
)
from sqlalchemy import event
from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import Movie

DATA_URL = "data:image/avif;base64,QUJD"
REMOTE_URL = "https://example.com/poster.jpg"

LISTINGS = {
    "paginado": lambda repo: repo.list_paginated(10, 0)[0],
    "filtrado": lambda repo: repo.list_filtered(MovieFilter(), 10, 0)[0],
    "busqueda": lambda repo: repo.search_paginated("Peli", 10, 0)[0],
    "recientes": lambda repo: repo.get_recent(10),
}


def _save(session, poster):
    repo = PostgresMovieRepository(session)
    saved = repo.save(
        Movie(title="Peli", path="/m/p", filename="p.mkv", poster=poster)
    )
    session.expunge_all()
    return repo, str(saved.id)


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


@pytest.mark.parametrize("listado", LISTINGS)
def test_listado_indica_que_hay_poster_sin_cargarlo(session, connection, listado):
    repo, _ = _save(session, DATA_URL)

    with _sentencias(connection) as sentencias:
        [movie] = LISTINGS[listado](repo)

    assert movie.poster is None
    assert movie.has_poster
    assert _movie_list_out(movie)["has_poster"] is True
    assert _movie_out(movie).has_poster is True
    assert _movie_out(movie).poster is None
    # count(*) envuelve las columnas en una subconsulta, pero no las transfiere.
    sql = " ".join(s for s in sentencias if not s.startswith("SELECT count"))
    assert "movies.poster_image AS" not in sql
    assert "movies.poster AS" not in sql


@pytest.mark.parametrize("listado", LISTINGS)
def test_listado_conserva_la_url_externa(session, listado):
    repo, _ = _save(session, REMOTE_URL)

    [movie] = LISTINGS[listado](repo)

    assert movie.poster == REMOTE_URL
    assert movie.has_poster


def test_sin_poster(session):
    repo, _ = _save(session, None)

    [movie] = repo.list_paginated(10, 0)[0]

    assert not movie.has_poster


def test_actualizar_una_entidad_de_listado_no_borra_el_poster(session):
    repo, movie_id = _save(session, DATA_URL)
    [listed] = repo.list_paginated(10, 0)[0]
    listed.title = "Otro"

    repo.update(listed)
    session.expunge_all()

    assert repo.get_by_id(movie_id).poster == DATA_URL
