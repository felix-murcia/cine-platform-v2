"""Characterization tests for movie sync behavior in SyncCatalogUseCase.

Locks current behavior before MovieSyncProcessor extraction.
Only covers real gaps not already asserted by existing tests.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Movie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


def _make_use_case(*, movie_reader=None, movie_writer=None, metadata=None, poster=None):
    movie_reader = movie_reader or Mock(spec=["search", "list_all", "get_by_imdb_id"])
    movie_reader.search.return_value = []
    movie_reader.get_by_imdb_id.return_value = None
    movie_writer = movie_writer or Mock(spec=["save", "update", "delete", "rollback"])
    serie_reader = Mock(spec=["search", "list_all"])
    serie_reader.search.return_value = []
    serie_reader.list_all.return_value = []
    serie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    metadata = metadata or AsyncMock()
    poster = poster or Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)
    parser = MediaFilenameParser()
    uc = SyncCatalogUseCase(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=parser,
        movies_folder="/movies",
        series_folder="/series",
    )
    return uc, {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "metadata": metadata,
        "poster": poster,
    }


@pytest.mark.asyncio
async def test_sync_single_movie_fetch_metadata_exception_creates_local():
    """fetch_metadata raises: movie created as local, imdb_failures++, no result.errors."""
    metadata = AsyncMock()
    metadata.fetch_metadata.side_effect = RuntimeError("imdb down")
    uc, mocks = _make_use_case(metadata=metadata)

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.created == 1
    assert result.imdb_failures == 1
    assert result.imdb_success == 0
    assert result.errors == []
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.metadata_source == "local"
    assert saved.imdb_id is None


@pytest.mark.asyncio
async def test_sync_single_movie_poster_na_skips_download():
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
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
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=b"x")
    uc, mocks = _make_use_case(metadata=metadata, poster=poster)

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.getsize",
            return_value=100,
        ),
    ):
        await uc._sync_single_movie("/movies/action/Movie.mp4", SyncResult())

    poster.download_and_convert_to_avif.assert_not_called()
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.poster is None


@pytest.mark.asyncio
async def test_sync_single_movie_poster_download_returns_none():
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
        "Year": "2024",
        "imdbID": "tt1",
        "Poster": "http://img/poster.jpg",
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
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)
    uc, mocks = _make_use_case(metadata=metadata, poster=poster)

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.created == 1
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.poster is None
    assert saved.thumbnail == "http://img/poster.jpg"


@pytest.mark.asyncio
async def test_sync_single_movie_poster_download_raises_still_creates():
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
        "Year": "2024",
        "imdbID": "tt1",
        "Poster": "http://img/poster.jpg",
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
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(side_effect=RuntimeError("boom"))
    uc, mocks = _make_use_case(metadata=metadata, poster=poster)

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.created == 1
    assert result.errors == []
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.poster is None


@pytest.mark.asyncio
async def test_sync_single_movie_incomplete_metadata_uses_safe_defaults():
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
        "Year": "bad",
        "imdbID": "tt1",
        "Poster": "N/A",
        "Plot": None,
        "Genre": None,
        "Director": None,
        "Actors": None,
        "imdbRating": "N/A",
        "Runtime": "N/A",
        "Language": None,
        "Country": None,
        "Awards": None,
        "BoxOffice": None,
        "Production": None,
    }
    uc, mocks = _make_use_case(metadata=metadata)

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/action/Movie.mp4", result)

    assert result.created == 1
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.runtime is None
    assert saved.duration is None
    assert saved.imdb_rating is None
    assert saved.size is None
    assert saved.trailer_url is None


@pytest.mark.asyncio
async def test_sync_single_movie_existing_by_title_skips_without_imdb():
    """Existing by title search (not filename match) causes skip; no IMDB fetch."""
    existing = Movie(title="My Movie", filename="other.mp4", path="/movies/other.mp4")
    movie_reader = Mock(spec=["search", "list_all", "get_by_imdb_id"])
    movie_reader.get_by_imdb_id.return_value = None
    movie_reader.search.return_value = [existing]
    metadata = AsyncMock()
    uc, mocks = _make_use_case(movie_reader=movie_reader, metadata=metadata)
    # _make_use_case normalizes defaults; enforce this scenario explicitly.
    mocks["movie_reader"].search.return_value = [existing]

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/action/My Movie.mp4", result)

    assert result.skipped == 1
    metadata.fetch_metadata.assert_not_called()
    mocks["movie_writer"].save.assert_not_called()


@pytest.mark.asyncio
async def test_execute_uses_sync_single_movie_instance_seam():
    """execute() must call self._sync_single_movie (monkeypatch seam)."""
    uc, _mocks = _make_use_case()
    called = []

    async def fake(file_path, result):
        called.append(file_path)

    uc._sync_single_movie = fake  # instance monkeypatch
    uc._find_all_video_files = Mock(
        side_effect=lambda base: ["/movies/a.mp4"] if base == uc._movies_folder else []
    )
    uc._serie_reader.list_all.return_value = []
    uc._movie_reader.list_all.return_value = []

    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        result = await uc.execute()

    assert called == ["/movies/a.mp4"]
    assert result.processed == 1


@pytest.mark.asyncio
async def test_extract_category_from_path_monkeypatch_affects_movie_sync():
    """Monkeypatching use_case._extract_category_from_path must affect movie sync."""
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "M",
        "Year": "2024",
        "imdbID": "tt1",
        "Poster": "N/A",
        "Plot": "p",
        "Genre": None,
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
    uc, mocks = _make_use_case(metadata=metadata)
    uc._extract_category_from_path = Mock(return_value="monkeypatched-category")

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.getsize",
            return_value=100,
        ),
    ):
        result = SyncResult()
        await uc._sync_single_movie("/movies/whatever/Movie.mp4", result)

    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.genre == "monkeypatched-category"


@pytest.mark.asyncio
async def test_injected_movie_sync_processor_is_used():
    """Optional movie_sync_processor injection must be honored."""
    processor = Mock()
    processor.sync_single_movie = AsyncMock()
    uc, mocks = _make_use_case()
    serie_reader = Mock(spec=["search", "list_all"])
    serie_reader.search.return_value = []
    serie_reader.list_all.return_value = []
    uc = SyncCatalogUseCase(
        movie_reader=mocks["movie_reader"],
        movie_writer=mocks["movie_writer"],
        serie_reader=serie_reader,
        serie_writer=Mock(spec=["save", "update", "delete", "rollback"]),
        metadata_provider=mocks["metadata"],
        poster_service=mocks["poster"],
        filename_parser=MediaFilenameParser(),
        movie_sync_processor=processor,
    )
    result = SyncResult()
    await uc._sync_single_movie("/movies/a.mp4", result)
    processor.sync_single_movie.assert_awaited_once_with("/movies/a.mp4", result)
