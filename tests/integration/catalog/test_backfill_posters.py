"""El backfill de metadatos locales guarda la imagen del póster (hallazgo 101)."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest
from scripts import download_missing_posters
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.movie_repository import PostgresMovieRepository
from src.catalog.adapters.persistence.serie_repository import PostgresSerieRepository
from src.catalog.application.services.local_metadata_backfill_processor import (
    LocalMetadataBackfillProcessor,
)
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Movie, Serie

URL = "https://externo.example/p.jpg"


def _backfill(session, descarga):
    movies = PostgresMovieRepository(session)
    series = PostgresSerieRepository(session)
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {"Poster": URL, "imdbID": "tt1"}
    poster = AsyncMock()
    poster.download_and_convert_to_avif.side_effect = [descarga, descarga]
    processor = LocalMetadataBackfillProcessor(
        movie_reader=movies,
        movie_writer=movies,
        serie_reader=series,
        serie_writer=series,
        metadata_provider=metadata,
        poster_service=poster,
    )
    movie = movies.save(Movie(title="P", path="/m/p", filename="p.mkv"))
    serie = series.save(Serie(name="S", path="/s"))
    with patch("asyncio.sleep", AsyncMock()):
        asyncio.run(processor.backfill_local_metadata(SyncResult()))
    session.expire_all()
    return movies, series, str(movie.id), str(serie.id)


@pytest.mark.parametrize(
    ("descarga", "imagen"), [(b"avif", b"avif"), (None, None), (OSError("x"), None)]
)
def test_guarda_la_imagen_y_conserva_la_url_de_origen(session, descarga, imagen):
    movies, series, movie_id, serie_id = _backfill(session, descarga)

    for repo, media_id in ((movies, movie_id), (series, serie_id)):
        poster = repo.get_poster(media_id)
        assert (poster and poster.content) == imagen
    assert session.scalar(select(MovieModel.poster)) == URL
    assert series.get_by_id(serie_id).poster == URL


def test_el_script_recoge_peliculas_que_solo_tienen_la_url_en_poster(
    session, connection
):
    PostgresMovieRepository(session).save(
        Movie(title="P", path="/m/p", filename="p.mkv", poster=URL)
    )
    session.flush()
    factory = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")

    with patch.object(download_missing_posters, "new_session", side_effect=factory):
        filas = download_missing_posters._find_missing(None)

    assert [fila[2] for fila in filas] == [URL]
