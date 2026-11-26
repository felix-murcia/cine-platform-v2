"""Unit tests for MovieSyncProcessor collaborator."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.movie_sync_processor import (
    MovieSyncProcessor,
)
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Movie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


def _make_processor(**overrides):
    movie_reader = overrides.get("movie_reader") or Mock(
        spec=["search", "list_all", "get_by_imdb_id"]
    )
    if "movie_reader" not in overrides:
        movie_reader.search.return_value = []
        movie_reader.get_by_imdb_id.return_value = None
    movie_writer = overrides.get("movie_writer") or Mock(
        spec=["save", "update", "delete", "rollback"]
    )
    metadata = overrides.get("metadata_provider") or AsyncMock()
    poster = overrides.get("poster_service") or Mock(
        spec=["download_and_convert_to_avif"]
    )
    if "poster_service" not in overrides:
        poster.download_and_convert_to_avif = AsyncMock(return_value=None)
    processor = MovieSyncProcessor(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=MediaFilenameParser(),
        extract_category_from_path=overrides.get(
            "extract_category_from_path", lambda p: "action"
        ),
        is_integrity_conflict=overrides.get("is_integrity_conflict", lambda e: False),
        safe_rollback=overrides.get("safe_rollback", lambda w: None),
        poster_delay_seconds=0,
    )
    return processor, {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "metadata": metadata,
        "poster": poster,
    }


@pytest.mark.asyncio
async def test_sync_single_movie_creates_new_movie_with_imdb():
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
        "Year": "2024",
        "imdbID": "tt1",
        "Poster": "N/A",
        "Plot": "p",
        "Genre": "Action",
        "Director": "D",
        "Actors": "A",
        "imdbRating": "7.0",
        "Runtime": "90 min",
        "Language": "en",
        "Country": "US",
        "Awards": "N/A",
        "BoxOffice": "N/A",
        "Production": "P",
        "Trailer": "N/A",
    }
    processor, mocks = _make_processor(metadata_provider=metadata)

    with (
        patch(
            "src.catalog.application.services.movie_sync_processor.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await processor.sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.created == 1
    assert result.imdb_success == 1
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.metadata_source == "imdb"
    assert saved.imdb_id == "tt1"


@pytest.mark.asyncio
async def test_sync_single_movie_skips_existing_by_filename():
    existing = Movie(title="Movie", filename="Movie.mp4", path="/movies/action/Movie.mp4")
    movie_reader = Mock(spec=["search", "list_all", "get_by_imdb_id"])
    movie_reader.search.return_value = [existing]
    movie_reader.get_by_imdb_id.return_value = None
    metadata = AsyncMock()
    processor, mocks = _make_processor(
        movie_reader=movie_reader, metadata_provider=metadata
    )

    result = SyncResult()
    await processor.sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.skipped == 1
    metadata.fetch_metadata.assert_not_called()
    mocks["movie_writer"].save.assert_not_called()


@pytest.mark.asyncio
async def test_try_enrich_existing_movie_updates_on_backfill():
    movie = Movie(
        title="Movie",
        filename="Movie.mp4",
        imdb_id="tt1",
        metadata_source="local",
        plot=None,
        genre="Action",
        director="D",
        actors="A",
        imdb_rating=7.0,
        runtime=90,
    )
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {"Plot": "plot", "Genre": "Drama"}
    processor, mocks = _make_processor(metadata_provider=metadata)

    result = SyncResult()
    enriched = await processor.try_enrich_existing_movie(movie, result)

    assert enriched is True
    assert result.imdb_success == 1
    mocks["movie_writer"].update.assert_called_once_with(movie)
    assert movie.plot == "plot"
    assert movie.metadata_source == "imdb"


@pytest.mark.asyncio
async def test_sync_single_movie_imdb_duplicate_updates_existing():
    existing = Movie(id="id1", title="Old", filename="old.mp4", imdb_id="tt1")
    movie_reader = Mock(spec=["search", "list_all", "get_by_imdb_id"])
    movie_reader.search.return_value = []
    movie_reader.get_by_imdb_id.return_value = existing
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "New",
        "Year": "2024",
        "imdbID": "tt1",
        "Poster": "N/A",
        "Plot": "p",
        "Genre": "G",
        "Director": "D",
        "Actors": "A",
        "imdbRating": "7.0",
        "Runtime": "90 min",
        "Language": "en",
        "Country": "US",
        "Awards": "N/A",
        "BoxOffice": "N/A",
        "Production": "P",
        "Trailer": "N/A",
    }
    processor, mocks = _make_processor(
        movie_reader=movie_reader, metadata_provider=metadata
    )

    with (
        patch(
            "src.catalog.application.services.movie_sync_processor.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await processor.sync_single_movie("/movies/action/New.mp4", result)

    mocks["movie_writer"].save.assert_not_called()
    mocks["movie_writer"].update.assert_called_once()
    assert result.updated == 1


@pytest.mark.asyncio
async def test_sync_single_movie_integrity_conflict_rolls_back_and_skips():
    movie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    movie_writer.save.side_effect = Exception("dup")
    rollback = Mock()
    processor, _ = _make_processor(
        movie_writer=movie_writer,
        is_integrity_conflict=lambda e: True,
        safe_rollback=rollback,
    )
    processor._metadata.fetch_metadata = AsyncMock(return_value=None)

    with (
        patch(
            "src.catalog.application.services.movie_sync_processor.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.movie_sync_processor.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await processor.sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.skipped == 1
    assert len(result.errors) == 1
    rollback.assert_called_once_with(movie_writer)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "existente_titulo, existente_year, archivo, se_crea",
    [
        # Título contenido en otro: son películas distintas.
        ("Alien Nation", 1988, "Alien (1979).mp4", True),
        # Remake: mismo título, distinto año.
        ("Dune", 1984, "Dune (2021).mp4", True),
        # Mismo título y año: es la misma película con otro nombre de archivo.
        ("dune", 2021, "Dune (2021).mp4", False),
    ],
)
async def test_identidad_de_pelicula_por_titulo_y_year(
    existente_titulo, existente_year, archivo, se_crea
):
    existing = Movie(
        title=existente_titulo,
        year=existente_year,
        filename="otro.mp4",
        path="/movies/otro.mp4",
    )
    movie_reader = Mock(spec=["search", "list_all", "get_by_imdb_id"])
    movie_reader.search.return_value = [existing]
    movie_reader.get_by_imdb_id.return_value = None
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None
    processor, mocks = _make_processor(
        movie_reader=movie_reader, metadata_provider=metadata
    )

    await processor.sync_single_movie(f"/movies/action/{archivo}", SyncResult())

    assert mocks["movie_writer"].save.called is se_crea
