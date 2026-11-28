"""Hallazgo 25: los scripts de catálogo componen contra una base desechable.

Repositorios reales; solo se sustituyen IMDb y la descarga de pósters.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from scripts import (
    backfill_by_imdb_id,
    backfill_local_movies,
    backfill_metadata,
    download_missing_posters,
    fix_years,
    sync_catalog,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.serie_model import SerieModel
from src.shared.persistence.base import Base

MOVIE_ID = str(uuid4())
SERIE_ID = str(uuid4())
IMDB = {"Title": "Alfa", "Plot": "Sinopsis", "Genre": "Drama", "Year": "1999"}


@pytest.fixture
def db(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'scripts.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    with factory() as session:
        session.add(
            MovieModel(
                id=MOVIE_ID,
                title="Alfa",
                year=2001,
                path="/a.mp4",
                filename="a.mp4",
                imdb_id="tt1",
                thumbnail="http://poster.test/a.jpg",
                metadata_source="local",
            )
        )
        session.add(SerieModel(id=SERIE_ID, name="Beta", path="/b", imdb_id="tt2"))
        session.commit()
    yield factory
    engine.dispose()


def _run(script, db, **arguments):
    metadata = MagicMock()
    metadata.fetch_metadata = AsyncMock(return_value=dict(IMDB))
    metadata.close = AsyncMock()
    with (
        patch.object(script, "new_session", side_effect=db),
        patch.object(script, "metadata_provider", return_value=metadata),
        patch("asyncio.sleep", AsyncMock()),
    ):
        asyncio.run(script.main(**arguments))


def _movie(db):
    with db() as session:
        movie = session.get(MovieModel, MOVIE_ID)
        return movie.year, movie.plot, movie.metadata_source


@pytest.mark.parametrize(
    ("script", "esperado"),
    [
        (backfill_by_imdb_id, (1999, "Sinopsis", "imdb")),
        # Solo adopta el año de IMDb si difiere como mucho en uno.
        (backfill_local_movies, (2001, "Sinopsis", "imdb")),
        (fix_years, (1999, None, "local")),
    ],
)
def test_el_script_persiste_en_la_pelicula(db, script, esperado):
    _run(script, db, dry_run=False, limit=None)

    assert _movie(db) == esperado


@pytest.mark.parametrize(
    "script", [backfill_by_imdb_id, backfill_local_movies, fix_years]
)
def test_el_ensayo_no_escribe(db, script):
    _run(script, db, dry_run=True, limit=None)

    assert _movie(db) == (2001, None, "local")


@pytest.mark.parametrize(("dry_run", "sinopsis"), [(False, "Sinopsis"), (True, None)])
def test_backfill_metadata_completa_peliculas_y_series(db, dry_run, sinopsis):
    _run(backfill_metadata, db, limit=None, dry_run=dry_run)

    with db() as session:
        assert session.get(MovieModel, MOVIE_ID).plot == sinopsis
        assert session.get(SerieModel, SERIE_ID).plot == sinopsis


@pytest.mark.parametrize(
    ("dry_run", "limit", "imagen"),
    [(False, None, b"avif"), (False, 1, b"avif"), (True, None, None)],
)
def test_descarga_de_posters(db, dry_run, limit, imagen):
    poster = MagicMock()
    poster.download_and_convert_to_avif = AsyncMock(return_value=b"avif")
    with (
        patch.object(download_missing_posters, "new_session", side_effect=db),
        patch.object(download_missing_posters, "poster_service", return_value=poster),
    ):
        asyncio.run(download_missing_posters.main(dry_run=dry_run, limit=limit))

    with db() as session:
        assert session.get(MovieModel, MOVIE_ID).poster_image == imagen


@pytest.mark.parametrize(("limit", "esperados"), [(None, 3), (2, 2), (0, 0)])
def test_sync_catalog_procesa_como_maximo_limit_archivos(
    tmp_path, db, limit, esperados
):
    for nombre in ("a", "b", "c"):
        (tmp_path / "pelis" / nombre).mkdir(parents=True)
        (tmp_path / "pelis" / nombre / f"{nombre}.mp4").touch()
    metadata = MagicMock()
    metadata.fetch_metadata = AsyncMock(return_value=None)

    with (
        patch.object(sync_catalog, "MOVIES_FOLDER", str(tmp_path / "pelis")),
        patch.object(sync_catalog, "SERIES_FOLDER", str(tmp_path / "series")),
        patch.object(sync_catalog, "metadata_provider", return_value=metadata),
        patch.object(sync_catalog, "poster_service", return_value=MagicMock()),
        db() as session,
    ):
        use_case = sync_catalog._build_use_case(session, None, limit)
        result = asyncio.run(use_case.execute())

    assert result.processed == esperados


def _sincronizar(tmp_path, db):
    metadata = MagicMock()
    metadata.fetch_metadata = AsyncMock(return_value=None)
    with (
        patch.object(sync_catalog, "MOVIES_FOLDER", str(tmp_path / "pelis")),
        patch.object(sync_catalog, "SERIES_FOLDER", str(tmp_path / "series")),
        patch.object(sync_catalog, "metadata_provider", return_value=metadata),
        patch.object(sync_catalog, "poster_service", return_value=MagicMock()),
        patch("asyncio.sleep", AsyncMock()),
        db() as session,
    ):
        asyncio.run(sync_catalog._build_use_case(session, None, None).execute())


def _episodios(db):
    with db() as session:
        serie = session.query(SerieModel).filter_by(name="Dark").one()
        return {e.filename: e.id for e in serie.episodes}


@pytest.fixture
def temporada(tmp_path):
    carpeta = tmp_path / "series" / "Dark" / "S01"
    carpeta.mkdir(parents=True)
    for numero in (1, 2, 3):
        (carpeta / f"Dark-S01E0{numero}.mp4").touch()
    return carpeta


def test_sync_retira_el_episodio_borrado_y_conserva_el_renombrado(
    tmp_path, db, temporada
):
    _sincronizar(tmp_path, db)
    antes = _episodios(db)
    (temporada / "Dark-S01E01.mp4").rename(temporada / "Dark-S01E01-v2.mp4")
    (temporada / "Dark-S01E02.mp4").unlink()

    _sincronizar(tmp_path, db)

    assert _episodios(db) == {
        "Dark-S01E01-v2.mp4": antes["Dark-S01E01.mp4"],
        "Dark-S01E03.mp4": antes["Dark-S01E03.mp4"],
    }


def test_sync_conserva_los_episodios_de_una_serie_sin_ningun_video(
    tmp_path, db, temporada
):
    _sincronizar(tmp_path, db)
    antes = _episodios(db)
    for archivo in temporada.iterdir():
        archivo.unlink()
    # Otra serie con vídeo: el barrido de la raíz no queda vacío.
    otra = tmp_path / "series" / "Otra" / "S01"
    otra.mkdir(parents=True)
    (otra / "Otra-S01E01.mp4").touch()

    _sincronizar(tmp_path, db)

    assert _episodios(db) == antes
