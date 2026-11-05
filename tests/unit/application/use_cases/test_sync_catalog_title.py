"""Test unitario: Que el use case pase el título limpio a fetch_metadata."""
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock

from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase, SyncResult
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


@pytest.mark.asyncio
async def test_sync_single_movie_passes_clean_title_to_fetch_metadata():
    """_sync_single_movie debe pasar el título limpio (del parser) a fetch_metadata,
    no el nombre de archivo crudo.

    El parser extrae "Kick-Ass" de "Kick-Ass-(2010)-optimized.mp4",
    y el caso de uso debe pasar "Kick-Ass" a fetch_metadata, no el filename completo.
    """
    # --- Red: mocks aislados ---
    mock_movie_reader = Mock()
    mock_movie_reader.search.return_value = []

    mock_movie_writer = Mock()
    mock_movie_writer.save.return_value = None

    mock_serie_reader = Mock()
    mock_serie_reader.search.return_value = []

    mock_serie_writer = Mock()
    mock_serie_writer.save.return_value = None

    # Mock parser que extrae título limpio
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Kick-Ass"
    mock_parser.parse_movie.return_value.year = 2010
    mock_parser.parse_movie.return_value.is_optimized = True

    # Mock provider que captura el título recibido
    received_title = None

    async def capture_fetch_metadata(title: str, media_type: str | None = None):
        nonlocal received_title
        received_title = title
        return None

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata = capture_fetch_metadata

    mock_poster = Mock(spec=["download_and_convert_to_avif"])

    use_case = SyncCatalogUseCase(
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
    )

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