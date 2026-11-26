"""Consultas específicas de sincronización (A-14)."""

from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
)
from adapters.outgoing.repositories.postgresql.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.domain.models import CatalogEntryRef, Movie, Serie


def _movie(repo, title, year=2000, source="imdb"):
    return repo.save(
        Movie(
            title=title,
            year=year,
            path=f"/m/{title}-{year}.mkv",
            filename=f"{title}-{year}.mkv",
            metadata_source=source,
        )
    )


def test_pelicula_por_nombre_de_fichero(session):
    repo = PostgresMovieRepository(session)
    alien = _movie(repo, "Alien")
    _movie(repo, "Aliens")

    assert repo.find_by_filename("Alien-2000.mkv").id == alien.id
    assert repo.find_by_filename("alien") is None


def test_peliculas_por_titulo_exacto_y_anio(session):
    repo = PostgresMovieRepository(session)
    alien = _movie(repo, "Alien", 1979)
    _movie(repo, "Aliens", 1979)
    _movie(repo, "Alien", 2003)
    sin_anio = _movie(repo, "Heat", None)

    assert [m.id for m in repo.find_by_title_and_year("ALIEN", 1979)] == [alien.id]
    assert [m.id for m in repo.find_by_title_and_year("Heat", None)] == [sin_anio.id]


def test_titulo_con_comodines_no_se_interpreta(session):
    repo = PostgresMovieRepository(session)
    _movie(repo, "Alien")

    assert repo.find_by_title_and_year("Al%", 2000) == []


def test_peliculas_por_origen_de_metadatos(session):
    repo = PostgresMovieRepository(session)
    local = _movie(repo, "Casera", source="local")
    _movie(repo, "Alien")

    assert [m.id for m in repo.list_by_metadata_source("local")] == [local.id]


def test_referencias_de_peliculas(session):
    repo = PostgresMovieRepository(session)
    alien = _movie(repo, "Alien")

    assert repo.list_file_refs() == [
        CatalogEntryRef(id=alien.id, title="Alien", path="/m/Alien-2000.mkv")
    ]


def test_serie_por_nombre_exacto(session):
    repo = PostgresSerieRepository(session)
    dark = repo.save(Serie(name="Dark", path="/s/dark"))
    repo.save(Serie(name="Dark Matter", path="/s/dm"))

    assert repo.find_by_name("Dark").id == dark.id
    assert repo.find_by_name("dar") is None


def test_series_por_origen_y_referencias(session):
    repo = PostgresSerieRepository(session)
    local = repo.save(Serie(name="Casera", path="/s/c", metadata_source="local"))
    repo.save(Serie(name="Dark", path="/s/dark", metadata_source="imdb"))

    assert [s.id for s in repo.list_by_metadata_source("local")] == [local.id]
    assert sorted(repo.list_file_refs(), key=lambda r: r.title) == [
        CatalogEntryRef(id=local.id, title="Casera", path="/s/c"),
        CatalogEntryRef(id=repo.find_by_name("Dark").id, title="Dark", path="/s/dark"),
    ]
