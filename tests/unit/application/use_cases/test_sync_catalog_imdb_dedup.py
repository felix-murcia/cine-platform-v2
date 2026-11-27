"""Test: si el imdb_id ya existe en otra película, actualizar en lugar de insertar.

Evita violar el UNIQUE(imdb_id) cuando dos archivos distintos comparten el
mismo imdb_id (p. ej. "La Herencia De Valdemar 2" y "La Herencia Valdemar").
"""
from unittest.mock import AsyncMock, Mock

import pytest
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Movie
from tests.support.catalog_readers import cargar, lector_peliculas, lector_series
from src.shared.adapters.local_file_system import LocalFileSystem


@pytest.mark.asyncio
async def test_sync_single_movie_updates_when_imdb_id_already_exists():
    """Si el imdb_id de la nueva película ya existe en otra fila, se actualiza
    la existente en lugar de insertar (evita violar UNIQUE(imdb_id))."""
    existing = Movie(
        id="existing-id",
        title="La Herencia Valdemar",
        filename="La Herencia Valdemar.mp4",
        imdb_id="tt1242744",
        metadata_source="imdb",
    )

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    mock_movie_reader.get_by_imdb_id.return_value = existing

    mock_movie_writer = Mock()
    mock_movie_writer.save.return_value = None
    mock_movie_writer.update.return_value = existing

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()

    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "La Herencia De Valdemar 2"
    mock_parser.parse_movie.return_value.year = 2010
    mock_parser.parse_movie.return_value.is_optimized = False

    async def fetch_metadata(title, year=None, media_type=None, imdb_id=None):
        return {
            "Title": "La Herencia De Valdemar 2",
            "Year": "2010",
            "imdbID": "tt1242744",
            "Plot": "Sinopsis de prueba.",
            "Genre": "Terror",
            "Director": "Director X",
            "Actors": "Actor A",
            "imdbRating": "5.0",
            "Runtime": "100 min",
            "Language": "Español",
            "Country": "España",
            "Awards": "",
            "BoxOffice": "",
            "Production": "",
            "Poster": "N/A",
            "Trailer": None,
        }

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata = fetch_metadata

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

    test_file_path = "/movies/La Herencia De Valdemar 2.mp4"
    result = SyncResult()
    await use_case._sync_single_movie(test_file_path, result)

    # No debe insertar (save no llamado) ni fallar por UNIQUE(imdb_id)
    mock_movie_writer.save.assert_not_called()
    # Debe actualizar la existente
    mock_movie_writer.update.assert_called_once()
    updated = mock_movie_writer.update.call_args[0][0]
    assert updated.id == "existing-id"
    assert updated.imdb_id == "tt1242744"
    assert result.updated == 1
    assert result.created == 0
    assert result.errors == []
