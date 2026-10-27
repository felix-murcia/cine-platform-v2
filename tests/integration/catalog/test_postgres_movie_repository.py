"""Tests de integración TDD - PostgresMovieRepository (prioridad 1-3)"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
)
from infrastructure.database.models.base import Base
from infrastructure.database.models.movie import MovieModel
from src.catalog.domain.models import Movie


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine)
    return Session()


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
        repo = PostgresMovieRepository(session)
        movie = repo.save(Movie(title="ToDelete", year=2022))
        assert repo.delete(str(movie.id)) is True
        assert repo.get_by_id(str(movie.id)) is None

    def test_list_paginated_respects_limit_offset(self, session):
        repo = PostgresMovieRepository(session)
        for i in range(25):
            repo.save(Movie(title=f"Movie {i}", year=2020 + i % 3))

        items, total = repo.list_paginated(limit=10, offset=10)
        assert total == 25
        assert len(items) == 10
        assert items[0].title == "Movie 10"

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
