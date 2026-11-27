"""Test unitario: Que el use case pase el título limpio a fetch_metadata."""
import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Movie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from tests.support.catalog_readers import cargar, lector_peliculas, lector_series
from src.shared.adapters.local_file_system import LocalFileSystem


@pytest.mark.asyncio
async def test_sync_single_movie_passes_clean_title_to_fetch_metadata():
    """_sync_single_movie debe pasar el título limpio (del parser) a fetch_metadata,
    no el nombre de archivo crudo.

    El parser extrae "Kick-Ass" de "Kick-Ass-(2010)-optimized.mp4",
    y el caso de uso debe pasar "Kick-Ass" a fetch_metadata, no el filename completo.
    """
    # --- Red: mocks aislados ---
    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()
    mock_movie_writer.save.return_value = None

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()
    mock_serie_writer.save.return_value = None

    # Mock parser que extrae título limpio
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Kick-Ass"
    mock_parser.parse_movie.return_value.year = 2010
    mock_parser.parse_movie.return_value.is_optimized = True

    # Mock provider que captura el título recibido
    received_title = None

    async def capture_fetch_metadata(
        title: str, year=None, media_type: str | None = None, imdb_id=None
    ):
        nonlocal received_title
        received_title = title
        return None

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata = capture_fetch_metadata

    mock_poster = Mock(spec=["download_and_convert_to_avif"])

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    # Llamar directamente a _sync_single_movie con filename crudo
    test_filename = "Kick-Ass-(2010)-optimized.mp4"
    test_file_path = f"/movies/{test_filename}"

    result = SyncResult()
    await use_case._sync_single_movie(test_file_path, result)

    # --- Verificación ---
    # El título recibido debe ser "Kick-Ass" (limpio), no el filename crudo
    assert received_title == "Kick-Ass", f"""
    fetch_metadata recibió título incorrecto: {received_title!r}
    Debía recibir el título limpio "Kick-Ass" (que el parser extrae del filename),
    no el filename crudo "Kick-Ass-(2010)-optimized.mp4".
    """

    # Cuando IMDB falla (retorna None), la película se inserta como "local"
    assert result.imdb_failures == 1
    assert result.created == 1
    assert result.errors == []


@pytest.mark.asyncio
async def test_sync_single_movie_backfills_existing_movie_without_plot():
    """Backfill: película existente con imdb_id y sin plot se re-enriquece
    desde IMDb y se persiste en BD (el detalle lee de la BD, como el legacy)."""
    # Película existente en BD con imdb_id pero sin sinopsis
    existing = Movie(
        title="The Burrowers",
        filename="The Burrowers-(2008).mp4",
        imdb_id="tt1234567",
        plot=None,
        path="/movies/The Burrowers-(2008).mp4",
    )

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [existing])

    mock_movie_writer = Mock()
    mock_movie_writer.update.return_value = existing

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()

    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "The Burrowers"
    mock_parser.parse_movie.return_value.year = 2008
    mock_parser.parse_movie.return_value.is_optimized = False

    # Provider devuelve metadatos con sinopsis (búsqueda por imdb_id)
    async def fetch_by_imdb(title: str, imdb_id: str | None = None,
                            media_type: str | None = None):
        assert imdb_id == "tt1234567", f"Debe buscar por imdb_id, recibió {imdb_id!r}"
        return {
            "Plot": "Una búsqueda desesperada en el salvaje oeste.",
            "Genre": "Western, Terror",
            "Director": "J.T. Petty",
            "imdbRating": "6.1",
            "Runtime": "98 min",
        }

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.side_effect = fetch_by_imdb

    mock_poster = Mock(spec=["download_and_convert_to_avif"])

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    test_file_path = "/movies/The Burrowers-(2008).mp4"
    result = SyncResult()
    await use_case._sync_single_movie(test_file_path, result)

    # fetch_metadata se llamó por imdb_id (no solo por título)
    assert mock_metadata.fetch_metadata.called
    _, kwargs = mock_metadata.fetch_metadata.call_args
    assert kwargs.get("imdb_id") == "tt1234567"

    # Se persitió el enriquecimiento en BD
    mock_movie_writer.update.assert_called_once()
    updated_movie = mock_movie_writer.update.call_args[0][0]
    assert updated_movie.plot == "Una búsqueda desesperada en el salvaje oeste."
    assert updated_movie.genre == "Western, Terror"
    assert updated_movie.director == "J.T. Petty"
    assert updated_movie.imdb_rating == 6.1
    assert updated_movie.runtime == 98
    assert updated_movie.metadata_source == "imdb"

    # Contadores
    assert result.updated == 1
    assert result.imdb_success == 1
