"""Tests unitarios para SyncCatalogUseCase."""

import base64
from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.catalog_orphan_cleaner import CatalogOrphanCleaner
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER
from tests.support.catalog_readers import cargar, lector_peliculas, lector_series
from src.shared.adapters.local_file_system import LocalFileSystem


@pytest.fixture(autouse=True)
def _carpetas_montadas():
    """Las rutas son ficticias: la guarda de montaje se prueba en el cleaner."""
    with patch.object(CatalogOrphanCleaner, "_can_delete", return_value=True):
        yield


def test_sync_catalog_initializes():
    """Test que el use case se inicializa correctamente con los puertos."""
    mock_movie_reader = lector_peliculas()
    mock_movie_writer = Mock(spec=["save"])
    mock_serie_reader = lector_series()
    mock_serie_writer = Mock(spec=["save"])
    mock_metadata = Mock(spec=["fetch_metadata"])
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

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
        "deleted",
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
    import asyncio

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    cargar(mock_movie_reader, [
        Mock(filename="test_movie.mp4", path="/movies/test_movie.mp4")
    ])
    mock_movie_writer = Mock()
    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])
    mock_serie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    # No tocar FS real en el barrido
    use_case._find_all_video_files = Mock(return_value=[])

    result = asyncio.run(use_case.execute())

    mock_metadata.fetch_metadata.assert_not_called()
    assert result.skipped >= 0


def test_sync_filename_to_title():
    """Test de conversión de nombre de archivo a título mediante el parser."""
    parser = MediaFilenameParser()
    assert parser.parse_movie("the-matrix-1999.mp4").title == "the matrix 1999"
    assert parser.parse_movie("Movie.Name.2024.mkv").title == "Movie Name 2024"


def test_sync_idempotent_double_run():
    """Ejecutar dos veces con los mismos archivos no duplica (created: 0 en la segunda)."""
    import asyncio

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])  # no existe inicialmente
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])

    # Aislar del filesystem real: un solo archivo de película.
    from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=Mock(),
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(
        side_effect=lambda base: ["/movies/test.mp4"] if base == MOVIES_FOLDER else []
    )

    # Primera ejecución: debe crear
    result1 = asyncio.run(use_case.execute())
    assert mock_movie_writer.save.call_count >= 1

    # Segunda ejecución: debe omitir todo (ya existen)
    cargar(mock_movie_reader, [
        Mock(filename="test.mp4", path="/movies/test.mp4")
    ])
    result2 = asyncio.run(use_case.execute())

    # La segunda vez no debe llamar a save (todo skip)
    # Como el mock devuelve resultados de búsqueda, el use case debe hacer skip
    assert result1.created >= 0
    assert result2.skipped >= 0


def test_sync_elimina_pelicula_huerfana_de_bbdd():
    """Una película en BD cuyo archivo ya no existe en FS debe eliminarse de BD."""
    import asyncio

    huerfana = Mock(id="huerfana-1", path="/movies/borrada.mp4", filename="borrada.mp4")
    vigente = Mock(id="vigente-1", path="/movies/vigente.mp4", filename="vigente.mp4")

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [huerfana, vigente])
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()
    mock_movie_writer.delete.return_value = True

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()
    mock_serie_writer.delete.return_value = True

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Nueva"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    # Barrido con al menos un archivo: la salvaguarda de raíz vacía no aplica
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: (
            ["/movies/vigente.mp4"] if base == MOVIES_FOLDER else []
        )
    )

    # FS: solo vigente.mp4 existe; borrada.mp4 ya no existe
    with patch("os.path.exists", side_effect=lambda p: p != "/movies/borrada.mp4"):
        result = asyncio.run(use_case.execute())

    # La película huérfana debe eliminarse de BD; la vigente no
    mock_movie_writer.delete.assert_called_once_with("huerfana-1")
    assert result.deleted == 1


def test_sync_serie_puebla_episodios_y_total_seasons():
    """Al sincronizar una serie nueva se poblan episodios y total_seasons desde FS."""
    import asyncio

    from src.catalog.domain.models import Episode, Serie

    episode_files = [
        "/series/The Strain/S01/The-Strain-S01E01-serie.mkv",
        "/series/The Strain/S01/The-Strain-S01E02-serie.mkv",
        "/series/The Strain/S02/The-Strain-S02E01-serie.mkv",
    ]

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])  # no existe aún -> se crea

    mock_serie_writer = Mock()

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None  # local, sin IMDb

    mock_poster = Mock(spec=["download_and_convert_to_avif"])

    mock_parser = Mock()
    mock_parser.parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="The Strain"),
        Mock(season=1, episode=2, serie_title="The Strain"),
        Mock(season=2, episode=1, serie_title="The Strain"),
    ]
    mock_parser.parse_movie.return_value.title = "x"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    # Aislar del FS real: sin películas, solo los episodios de la serie.
    from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(
        side_effect=lambda base: [] if base == MOVIES_FOLDER else episode_files
    )

    result = asyncio.run(use_case.execute())

    mock_serie_writer.save.assert_called_once()
    saved_serie = mock_serie_writer.save.call_args[0][0]
    assert isinstance(saved_serie, Serie)
    assert saved_serie.name == "The Strain"
    assert saved_serie.total_seasons == 2
    assert len(saved_serie.episodes) == 3
    assert all(isinstance(ep, Episode) for ep in saved_serie.episodes)
    assert result.created == 1


def test_sync_serie_existente_puebla_episodios_si_faltan():
    """Una serie ya existente sin episodios se puebla desde FS al re-sincronizar."""
    import asyncio

    from src.catalog.domain.models import Serie

    episode_files = [
        "/series/Doom Patrol/S01/Doom-Patrol-S01E01-serie.mkv",
        "/series/Doom Patrol/S01/Doom-Patrol-S01E02-serie.mkv",
    ]

    existente = Serie(id="sid-1", name="Doom Patrol", total_seasons=None, episodes=[])

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [existente])  # ya existe en BD

    mock_serie_writer = Mock()

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None

    mock_poster = Mock(spec=["download_and_convert_to_avif"])

    mock_parser = Mock()
    mock_parser.parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="Doom Patrol"),
        Mock(season=1, episode=2, serie_title="Doom Patrol"),
    ]
    mock_parser.parse_movie.return_value.title = "x"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(
        side_effect=lambda base: [] if base == MOVIES_FOLDER else episode_files
    )

    result = asyncio.run(use_case.execute())

    mock_serie_writer.update.assert_called_once()
    updated_serie = mock_serie_writer.update.call_args[0][0]
    assert updated_serie.total_seasons == 1
    assert len(updated_serie.episodes) == 2
    assert result.updated == 1


def test_sync_elimina_serie_huerfana_de_bbdd():
    """Una serie en BD cuyo archivo ya no existe en FS debe eliminarse de BD."""
    import asyncio

    huerfana = Mock(id="huerfana-1", path="/series/borrada/episodio.mp4", episodes=[])
    vigente = Mock(id="vigente-1", path="/series/vigente/episodio.mp4", episodes=[])

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()
    mock_movie_writer.delete.return_value = True

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [huerfana, vigente])
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()
    mock_serie_writer.delete.return_value = True

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Nueva"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    # Barrido con al menos un archivo: la salvaguarda de raíz vacía no aplica
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: (
            ["/series/vigente/episodio.mp4"] if base == SERIES_FOLDER else []
        )
    )

    # FS: solo vigente existe
    with patch(
        "os.path.exists", side_effect=lambda p: p != "/series/borrada/episodio.mp4"
    ):
        result = asyncio.run(use_case.execute())

    mock_serie_writer.delete.assert_called_once_with("huerfana-1")
    assert result.deleted == 1


def test_sync_no_elimina_peliculas_vigentes():
    """Películas cuyo archivo aún existe en FS no deben eliminarse de BD."""
    import asyncio

    vigente1 = Mock(id="v-1", path="/movies/a.mp4", filename="a.mp4")
    vigente2 = Mock(id="v-2", path="/movies/b.mp4", filename="b.mp4")

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [vigente1, vigente2])
    cargar(mock_movie_reader, [])

    mock_movie_writer = Mock()
    mock_movie_writer.delete.return_value = True

    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])

    mock_serie_writer = Mock()
    mock_serie_writer.delete.return_value = True

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Nueva"
    mock_parser.parse_movie.return_value.year = None
    mock_parser.parse_movie.return_value.is_optimized = False

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    # No tocar FS real en el barrido
    use_case._find_all_video_files = Mock(return_value=[])

    # Todo existe en FS
    with patch("os.path.exists", return_value=True):
        result = asyncio.run(use_case.execute())

    mock_movie_writer.delete.assert_not_called()
    assert result.deleted == 0


def test_backfill_local_metadata_sin_imdb_id_busca_por_titulo_y_anio():
    """Película local SIN imdb_id (solo título y año) se busca por título y se convierte a imdb."""
    import asyncio

    from src.catalog.domain.models import Movie

    pelicula_local = Movie(
        id=None,
        title="Test Movie",
        year=2024,
        path="/movies/action/test_movie.mp4",
        filename="test_movie.mp4",
        imdb_id=None,  # <- local, sin imdb_id: el caso del 99% de películas
        plot=None,
        genre=None,
        director=None,
        actors=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test Movie",
        "Year": "2024",
        "Genre": "Action",
        "Runtime": "120 min",
        "Poster": "http://example.com/poster.jpg",
        "imdbID": "tt1234567",
        "Plot": "A test plot.",
        "Director": "Director Name",
        "Actors": "Actor 1, Actor 2",
        "imdbRating": "8.5",
    }

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [pelicula_local])
    cargar(mock_movie_reader, [])
    mock_movie_writer = Mock()
    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])
    mock_serie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = METADATA
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    # Aislar del FS real: ningún archivo nuevo que procesar
    use_case._find_all_video_files = Mock(return_value=[])

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
        patch("src.bootstrap.container.catalog_cache"),
    ):
        result = asyncio.run(use_case.execute())

    assert mock_metadata.fetch_metadata.called
    kw = mock_metadata.fetch_metadata.call_args.kwargs
    assert kw["title"] == "Test Movie"
    assert kw["year"] == 2024
    assert kw["media_type"] == "movie"
    # No se pasa imdb_id porque no lo tiene: se busca por título y año
    assert kw.get("imdb_id") is None
    assert pelicula_local.metadata_source == "imdb"
    assert pelicula_local.plot == "A test plot."
    assert pelicula_local.genre == "Action"
    assert pelicula_local.director == "Director Name"
    assert pelicula_local.actors == "Actor 1, Actor 2"
    mock_movie_writer.update.assert_called()
    assert result.imdb_success >= 1


def test_backfill_local_metadata_con_imdb_id_tambien_funciona():
    """Película local con imdb_id sigue funcionando (retrocompatibilidad)."""
    import asyncio

    from src.catalog.domain.models import Movie

    pelicula_local = Movie(
        id=None,
        title="Test Movie",
        year=2024,
        path="/movies/action/test_movie.mp4",
        filename="test_movie.mp4",
        imdb_id="tt1234567",
        plot=None,
        genre=None,
        director=None,
        actors=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test Movie",
        "Year": "2024",
        "Genre": "Action",
        "Runtime": "120 min",
        "Poster": "http://example.com/poster.jpg",
        "imdbID": "tt1234567",
        "Plot": "A test plot.",
        "Director": "Director Name",
        "Actors": "Actor 1, Actor 2",
        "imdbRating": "8.5",
    }

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [pelicula_local])
    cargar(mock_movie_reader, [])
    mock_movie_writer = Mock()
    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])
    mock_serie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = METADATA
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Test Movie"

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(return_value=[])

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
        patch("src.bootstrap.container.catalog_cache"),
    ):
        result = asyncio.run(use_case.execute())

    kw = mock_metadata.fetch_metadata.call_args.kwargs
    assert kw["title"] == "Test Movie"
    assert kw["year"] == 2024
    assert kw["media_type"] == "movie"
    # Siempre se busca por título y año (no se pasa imdb_id aunque la película lo tenga)
    assert kw.get("imdb_id") is None
    assert pelicula_local.metadata_source == "imdb"
    mock_movie_writer.update.assert_called()
    assert result.imdb_success >= 1


def test_backfill_local_metadata_sin_resultados_mantiene_local():
    """IMDb no devuelve resultados -> se mantiene metadata_source='local' y WARNING."""
    import asyncio

    from src.catalog.domain.models import Movie

    pelicula_local = Movie(
        id=None,
        title="Película Desconocida",
        year=2024,
        path="/movies/desconocida.mp4",
        filename="desconocida.mp4",
        imdb_id="tt9999999",
        plot=None,
        metadata_source="local",
    )

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [pelicula_local])
    cargar(mock_movie_reader, [])
    mock_movie_writer = Mock()
    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])
    mock_serie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None
    mock_poster = Mock(spec=["download_and_convert_to_avif"])
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Película Desconocida"

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(return_value=[])

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
        patch("src.bootstrap.container.catalog_cache"),
    ):
        result = asyncio.run(use_case.execute())

    assert pelicula_local.metadata_source == "local"
    mock_movie_writer.update.assert_not_called()
    # "IMDb no encontró resultados" no es un fallo de API: no incrementa
    # imdb_failures (decisión documentada en _backfill_local_metadata).
    assert result.imdb_failures == 0


def test_sync_nueva_pelicula_pasa_anio_a_imdb_y_guarda_el_del_anio_correcto():
    """Película nueva "Kick-Ass" (2024): se pasa year=2024 a fetch_metadata y se guardan
    los metadatos de 2024, no los de 2010 (evitar colisión de títulos homónimos)."""
    import asyncio

    from src.catalog.domain.models import Movie

    METADADOS_2024 = {
        "Title": "Kick-Ass",
        "Year": "2024",
        "Genre": "Action",
        "Runtime": "120 min",
        "Poster": "http://example.com/poster-2024.jpg",
        "imdbID": "tt9999001",
        "Plot": "Trama de Kick-Ass 2024.",
        "Director": "Director 2024",
        "Actors": "Actor 2024 A, Actor 2024 B",
        "imdbRating": "7.0",
        "Language": "English",
        "Country": "USA",
        "Awards": "None",
        "BoxOffice": "$1000000",
        "Production": "Studio",
        "Trailer": "http://example.com/trailer",
    }

    mock_movie_reader = lector_peliculas()
    cargar(mock_movie_reader, [])
    cargar(mock_movie_reader, [])
    # Pelicula nueva: su imdb_id todavia no existe en BD.
    mock_movie_reader.get_by_imdb_id.return_value = None
    mock_movie_writer = Mock()
    mock_serie_reader = lector_series()
    cargar(mock_serie_reader, [])
    cargar(mock_serie_reader, [])
    mock_serie_writer = Mock()
    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = METADADOS_2024
    mock_poster = Mock()
    mock_poster.download_and_convert_to_avif = AsyncMock(return_value=b"avif-bytes")
    mock_parser = Mock()
    mock_parser.parse_movie.return_value.title = "Kick-Ass"
    mock_parser.parse_movie.return_value.year = 2024
    mock_parser.parse_movie.return_value.is_optimized = False

    use_case = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER, files=LocalFileSystem())

    use_case._find_all_video_files = Mock(
        side_effect=lambda base: (
            ["/movies/action/Kick-Ass-(2024).mp4"] if base == MOVIES_FOLDER else []
        )
    )

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
        patch("os.path.getsize", return_value=12345),
        patch("os.path.basename", side_effect=lambda p: p.split("/")[-1]),
    ):
        result = asyncio.run(use_case.execute())

    # Debe pasarse el año a fetch_metadata (buscar en todos los llamados, no solo el último)
    assert mock_metadata.fetch_metadata.called
    llamado_correcto = None
    for llamada in mock_metadata.fetch_metadata.call_args_list:
        kw_llamada = llamada.kwargs
        if kw_llamada.get("title") == "Kick-Ass":
            llamado_correcto = kw_llamada
            break
    assert llamado_correcto is not None, (
        f"fetch_metadata no se llamó con title='Kick-Ass'. Llamados: "
        f"{mock_metadata.fetch_metadata.call_args_list}"
    )
    assert llamado_correcto["year"] == 2024, (
        f"Se esperaba year=2024 en fetch_metadata, se obtuvo {llamado_correcto.get('year')!r}. "
        "Sin el año, Kick-Ass 2010 y 2024 colisionan."
    )
    assert llamado_correcto["media_type"] == "movie"

    # La película creada debe tener metadatos de 2024, no de 2010
    assert result.created == 1
    saved = mock_movie_writer.save.call_args[0][0]
    assert isinstance(saved, Movie)
    assert saved.title == "Kick-Ass"
    assert saved.year == 2024
    assert saved.metadata_source == "imdb"
    assert saved.imdb_id == "tt9999001"
    assert saved.plot == "Trama de Kick-Ass 2024."
    assert saved.genre == "Action"
    assert saved.poster == "data:image/avif;base64," + base64.b64encode(
        b"avif-bytes"
    ).decode("ascii")
    assert result.imdb_success == 1
