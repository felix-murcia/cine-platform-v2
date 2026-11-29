"""Varias fichas sin archivo conviven en una base migrada (hallazgo 88)."""

from sqlalchemy.orm import sessionmaker
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.domain.models import Movie, Serie

from tests.integration.test_migrations import _alembic, _sql, base_vacia  # noqa: F401


def test_varias_peliculas_y_series_sin_archivo(base_vacia):  # noqa: F811
    url, engine = base_vacia
    _alembic(url, "upgrade", "0022_proposals")
    _sql(
        engine,
        "INSERT INTO movies (id, title, path, filename) VALUES ('v', 'Vieja', '', '')",
    )
    _alembic(url, "upgrade", "head")

    with sessionmaker(bind=engine)() as session:
        movies = PostgresMovieRepository(session)
        series = PostgresSerieRepository(session)
        saved = [movies.save(Movie(title=t, year=2000)) for t in ("A", "B")]
        for name in ("S", "T"):
            series.save(Serie(name=name))
        session.commit()

        assert [(movie.path, movie.filename) for movie in saved] == [("", "")] * 2
        assert {ref.path for ref in movies.list_file_refs()} == {""}
        assert {ref.path for ref in series.list_file_refs()} == {""}
    assert _sql(
        engine, "SELECT count(*) FROM movies WHERE path IS NULL AND filename IS NULL"
    ) == [(3,)]
