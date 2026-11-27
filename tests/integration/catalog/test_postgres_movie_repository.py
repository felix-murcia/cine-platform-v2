"""Tests de integración TDD - PostgresMovieRepository (prioridad 1-3)

Usa el fixture Postgres compartido de tests/conftest.py (DATABASE_URL real).
"""
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.domain.models import Movie


class TestPostgresMovieRepository:
    """PostgresMovieRepository - adaptador de salida PostgreSQL para IMovieReader/IMovieWriter"""

    def test_save_and_list_paginated(self, session):
        """RED/GREEN: guardar y listar paginado"""
        repo = PostgresMovieRepository(session)
        movie = Movie(
            title="Dune", year=2021, path="/media/dune.mkv",
            poster="dune.jpg", genre="Sci-Fi",
        )
        saved = repo.save(movie)

        assert saved.id is not None
        items, total = repo.list_paginated(limit=10, offset=0)
        assert total == 1
        assert len(items) == 1
        assert items[0].title == "Dune"

    def test_get_by_id(self, session):
        repo = PostgresMovieRepository(session)
        movie = repo.save(Movie(title="Inception", year=2010))

        found = repo.get_by_id(str(movie.id))
        assert found is not None
        assert found.title == "Inception"

    def test_get_by_id_not_found(self, session):
        repo = PostgresMovieRepository(session)
        assert repo.get_by_id("00000000-0000-0000-0000-000000000000") is None

    def test_update(self, session):
        repo = PostgresMovieRepository(session)
        movie = repo.save(Movie(title="Old", year=2000))
        movie.title = "New"
        updated = repo.update(movie)
        assert updated.title == "New"

    def test_delete(self, session):
        repo = PostgresMovieRepository(session, purgers=())
        movie = repo.save(Movie(title="ToDelete", year=2022))
        assert repo.delete(str(movie.id)) is True
        assert repo.get_by_id(str(movie.id)) is None

    def test_list_paginated_respects_limit_offset(self, session):
        repo = PostgresMovieRepository(session)
        for i in range(25):
            repo.save(Movie(title=f"Movie {i}", year=2020 + i % 3))

        page1, total = repo.list_paginated(limit=10, offset=0)
        page2, _ = repo.list_paginated(limit=10, offset=10)
        page3, _ = repo.list_paginated(limit=10, offset=20)

        assert total == 25
        assert [len(p) for p in (page1, page2, page3)] == [10, 10, 5]
        ids = [m.id for page in (page1, page2, page3) for m in page]
        assert len(ids) == len(set(ids)) == 25

    def test_list_paginated_pages_are_disjoint_when_sort_keys_tie(self, session):
        """Con empates en la columna de orden, las páginas no deben solaparse.

        25 películas con el mismo año: ordenar solo por year no es un orden
        total y LIMIT/OFFSET puede repetir filas entre páginas. El id debe
        desempatar de forma determinista.
        """
        repo = PostgresMovieRepository(session)
        for i in range(25):
            repo.save(Movie(title=f"Tie {i}", year=2020))

        pages = [
            repo.list_paginated(limit=10, offset=offset, sort="year", dir="desc")[0]
            for offset in (0, 10, 20)
        ]

        items = [m for page in pages for m in page]
        ids = [m.id for m in items]
        assert len(ids) == len(set(ids)) == 25

        # Con dir="desc" el orden total es (year desc, id desc): el id mas
        # grande primero. sorted(keys, reverse=True) refleja ese orden.
        keys = [(-m.year, m.id) for m in items]
        assert keys == sorted(keys, reverse=True)

    def test_list_paginated_sort_year_desc_returns_highest_year_first(self, session):
        """sort=year&dir=desc debe devolver la pelicula de mayor ano primero.

        El ORDER BY debe aplicarse sobre la columna year (desc) con desempate
        por id (desc), para que la paginacion sea estable y no haya duplicados
        entre paginas.
        """
        repo = PostgresMovieRepository(session)

        repo.save(Movie(title="Old Movie", year=1998))
        repo.save(Movie(title="Recent Movie", year=2024))
        repo.save(Movie(title="Mid Movie", year=2010))

        items, total = repo.list_paginated(limit=10, offset=0, sort="year", dir="desc")

        assert total == 3
        assert len(items) == 3
        # La primera debe ser la de mayor ano (2024), no "Peaky Blinders" ni otra
        # pelicula de menor ano.
        assert items[0].year == 2024
        assert items[0].title == "Recent Movie"
        assert items[1].year == 2010
        assert items[1].title == "Mid Movie"
        assert items[2].year == 1998
        assert items[2].title == "Old Movie"

    def test_get_by_genre(self, session):
        repo = PostgresMovieRepository(session)
        repo.save(Movie(title="A", genre="Sci-Fi"))
        repo.save(Movie(title="B", genre="Drama"))
        repo.save(Movie(title="C", genre="Sci-Fi"))

        items, total = repo.list_paginated(limit=10, offset=0)
        # list_paginated returns all; filter via get_by_genre
        sci_fi = repo.get_by_genre("Sci-Fi")
        assert len(sci_fi) == 2
        assert all(m.genre == "Sci-Fi" for m in sci_fi)
