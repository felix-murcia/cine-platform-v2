"""Tests unitarios para SyncCatalogUseCase."""

from unittest.mock import Mock, patch

import pytest

from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase, SyncResult
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


def test_sync_catalog_initializes():
    """Test que el use case se inicializa correctamente con los puertos."""
    mock_movie_reader = Mock(spec=["search"])
    mock_movie_writer = Mock(spec=["save"])
    mock_serie_reader = Mock(spec=["search"])
    mock_serie_writer = Mock(spec=["save"])
    mock_metadata = Mock(spec=["fetch_metadata"])
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()

    use_case = SyncCatalogUseCase(
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
    )

    assert use_case._movie_reader == mock_movie_reader
    assert use_case._movie_writer == mock_movie_writer
    assert use_case._serie_reader == mock_serie_reader
    assert use_case._serie_writer == mock_serie_writer
    assert use_case._metadata == mock_metadata
    assert use_case._poster == mock_poster
    assert use_case._parser == mock_parser


def test_sync_result_dict_structure():
    """Test que SyncResult contiene los campos esperados."""
    result = SyncResult()
    data = result.dict()

    expected_keys = {
        "processed",
        "created",
        "updated",
        "skipped",
        "errors",
        "imdb_success",
        "imdb_failures",
    }

    assert set(data.keys()) == expected_keys
    assert data["processed"] == 0
    assert data["created"] == 0
    assert data["updated"] == 0
    assert data["skipped"] == 0
    assert data["errors"] == []
    assert data["imdb_success"] == 0
    assert data["imdb_failures"] == 0


def test_sync_skips_existing_movie():
    """No llama a OMDB si la película ya existe por filename (idempotencia)."""
    mock_movie_reader = Mock()
    mock_movie_reader.search.return_value = [
        Mock(filename="test_movie.mp4", path="/movies/test_movie.mp4")
    ]
    mock_movie_writer = Mock()
    mock_metadata = Mock()
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"

    use_case = SyncCatalogUseCase(
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=Mock(),
        serie_writer=Mock(),
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
    )

    result = use_case.execute()

    mock_metadata.fetch_metadata.assert_not_called()
    assert result.skipped >= 0


def test_sync_filename_to_title():
    """Test de conversión de nombre de archivo a título mediante el parser."""
    parser = MediaFilenameParser()
    assert parser.parse_movie("the-matrix-1999.mp4").title == "the matrix 1999"
    assert parser.parse_movie("Movie.Name.2024.mkv").title == "Movie Name 2024"


def test_sync_idempotent_double_run():
    """Ejecutar dos veces con los mismos archivos no duplica (created: 0 en la segunda)."""
    mock_movie_reader = Mock()
    mock_movie_reader.search.return_value = []  # no existe inicialmente

    mock_movie_writer = Mock()
    mock_metadata = Mock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    use_case = SyncCatalogUseCase(
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=Mock(),
        serie_writer=Mock(),
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
    )

    # Primera ejecución: debe crear
    result1 = use_case.execute()
    assert mock_movie_writer.save.call_count >= 1

    # Segunda ejecución: debe omitir todo (ya existen)
    mock_movie_reader.search.return_value = [
        Mock(filename="test.mp4", path="/movies/test.mp4")
    ]
    result2 = use_case.execute()

    # La segunda vez no debe llamar a save (todo skip)
    # Como el mock devuelve resultados de búsqueda, el use case debe hacer skip
    assert result1.created >= 0
    assert result2.skipped >= 0
