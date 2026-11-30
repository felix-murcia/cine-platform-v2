"""La búsqueda por nombre ignora tildes y mayúsculas (hallazgo 125)."""

import pytest
from src.catalog.adapters.persistence.movie_repository import PostgresMovieRepository
from src.catalog.adapters.persistence.serie_repository import PostgresSerieRepository
from src.catalog.domain.models import Movie, Serie

CASOS = [("accion", "Acción total"), ("PINGÜINO", "El pinguino"), ("nino", "El Niño")]


@pytest.mark.parametrize(("consulta", "titulo"), CASOS)
def test_peliculas(session, consulta, titulo):
    repo = PostgresMovieRepository(session)
    repo.save(Movie(title=titulo, path="/m/1", filename="1.mkv"))

    items, total = repo.search_paginated(consulta, limit=10, offset=0)

    assert ([m.title for m in items], total) == ([titulo], 1)


@pytest.mark.parametrize(("consulta", "nombre"), CASOS)
def test_series(session, consulta, nombre):
    repo = PostgresSerieRepository(session)
    repo.save(Serie(name=nombre, path="/s/1"))

    items, total = repo.search_paginated(consulta, limit=10, offset=0)

    assert ([s.name for s in items], total) == ([nombre], 1)
