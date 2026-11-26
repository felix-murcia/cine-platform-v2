"""Orden estable, comodines literales y aleatoriedad en listados (M-03)."""

from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
)
from adapters.outgoing.repositories.postgresql.serie_repository import (
    PostgresSerieRepository,
)
from sqlalchemy import event
from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import Movie, Serie

TITLES = ["Delta", "Alfa", "Carlos", "Bravo"]


def _movies(session, titles=TITLES):
    repo = PostgresMovieRepository(session)
    for i, title in enumerate(titles):
        repo.save(Movie(title=title, path=f"/m/{i}", filename=f"{i}.mkv"))
    return repo


def _series(session, names=TITLES):
    repo = PostgresSerieRepository(session)
    for i, name in enumerate(names):
        repo.save(Serie(name=name, path=f"/s/{i}"))
    return repo


def test_peliculas_filtradas_y_buscadas_ordenadas_por_titulo(session):
    repo = _movies(session)

    filtradas, _ = repo.list_filtered(MovieFilter(), limit=10, offset=0)
    buscadas, _ = repo.search_paginated("a", limit=10, offset=0)

    assert [m.title for m in filtradas] == sorted(TITLES)
    assert [m.title for m in buscadas] == sorted(TITLES)


def test_series_listadas_y_buscadas_ordenadas_por_nombre(session):
    repo = _series(session)

    listadas, _ = repo.list_paginated(limit=10, offset=0)
    buscadas, _ = repo.search_paginated("a", limit=10, offset=0)

    assert [s.name for s in listadas] == sorted(TITLES)
    assert [s.name for s in buscadas] == sorted(TITLES)


def test_comodines_de_busqueda_son_literales(session):
    movies = _movies(session, ["100% Lobo", "1000 Lobos", "A_B", "AXB"])
    series = _series(session, ["100% Lobo", "1000 Lobos"])

    assert [m.title for m in movies.search_paginated("100%", 10, 0)[0]] == [
        "100% Lobo"
    ]
    assert [m.title for m in movies.search_paginated("a_b", 10, 0)[0]] == ["A_B"]
    assert [s.name for s in series.search_paginated("100%", 10, 0)[0]] == [
        "100% Lobo"
    ]


def test_aleatorias_se_ordenan_al_azar_en_la_base(session, connection):
    repo = _movies(session)
    consultas = []

    def anotar(conn, cursor, statement, *args):
        consultas.append(statement.lower())

    event.listen(connection, "before_cursor_execute", anotar)
    try:
        assert len(repo.get_random(2)) == 2
    finally:
        event.remove(connection, "before_cursor_execute", anotar)

    assert "order by random()" in consultas[-1]


def test_columna_de_orden_no_admitida_usa_la_fecha(session):
    repo = _movies(session)

    items, total = repo.list_paginated(limit=10, offset=0, sort="metadata")

    assert total == len(items) == len(TITLES)
