"""Tests de cobertura para SyncCatalogUseCase.

Cada test aísla el caso de uso con mocks. No usa base de datos real ni
toca el filesystem real (os.* mockeado).
"""

from contextlib import contextmanager
from unittest.mock import AsyncMock, Mock, patch

import pytest
from sqlalchemy.exc import IntegrityError
from src.catalog.application.services.catalog_orphan_cleaner import CatalogOrphanCleaner
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Episode, Movie, Serie

TEST_MOVIES_FOLDER = "/test/movies"
TEST_SERIES_FOLDER = "/test/series"

METADATA_IMDB = {
    "Title": "Test Movie",
    "Year": "2024",
    "Genre": "Action",
    "Runtime": "120 min",
    "Poster": "http://example.com/poster.jpg",
    "imdbID": "tt1234567",
    "Plot": "A test plot.",
    "Director": "Director Name",
    "Actors": "Actor 1, Actor 2",
    "Language": "English",
    "Country": "USA",
    "Awards": "None",
    "BoxOffice": "$1000000",
    "Production": "Studio",
    "imdbRating": "8.5",
    "Trailer": "http://example.com/trailer",
}

METADATA_IMDB_SERIE = {
    "Title": "Test Serie",
    "Year": "2020",
    "Genre": "Drama",
    "Runtime": "45 min",
    "Poster": "http://example.com/poster.jpg",
    "imdbID": "tt9999999",
    "Plot": "A test serie plot.",
    "Director": "Creator Name",
    "Actors": "Actor A, Actor B",
    "Language": "English",
    "Country": "USA",
    "Awards": "None",
    "BoxOffice": None,
    "Production": "Studio",
    "imdbRating": "9.0",
    "Trailer": "http://example.com/trailer",
}


@pytest.fixture(autouse=True)
def _carpetas_montadas():
    """Las rutas son ficticias: la guarda de montaje se prueba en el cleaner."""
    with patch.object(CatalogOrphanCleaner, "_can_delete", return_value=True):
        yield


def _make_parser_movie(title="Test Movie", year=2024, is_optimized=False):
    movie_meta = Mock()
    movie_meta.title = title
    movie_meta.year = year
    movie_meta.is_optimized = is_optimized
    parser = Mock()
    parser.parse_movie.return_value = movie_meta
    return parser


def _make_use_case():
    mock_movie_reader = Mock()
    mock_movie_reader.list_all.return_value = []
    mock_movie_reader.search.return_value = []
    # Una pelicula nueva tiene imdb_id que todavia no existe en BD.
    mock_movie_reader.get_by_imdb_id.return_value = None
    mock_movie_writer = Mock()

    mock_serie_reader = Mock()
    mock_serie_reader.list_all.return_value = []
    mock_serie_reader.search.return_value = []
    mock_serie_writer = Mock()

    mock_metadata = AsyncMock()
    mock_metadata.fetch_metadata.return_value = None

    mock_poster = Mock()
    mock_poster.download_and_convert_to_avif = AsyncMock(return_value=b"avif-bytes")

    mock_parser = _make_parser_movie()

    use_case = SyncCatalogUseCase(
        movie_reader=mock_movie_reader,
        movie_writer=mock_movie_writer,
        serie_reader=mock_serie_reader,
        serie_writer=mock_serie_writer,
        metadata_provider=mock_metadata,
        poster_service=mock_poster,
        filename_parser=mock_parser,
        movies_folder=TEST_MOVIES_FOLDER,
        series_folder=TEST_SERIES_FOLDER,
    )
    return use_case, {
        "movie_reader": mock_movie_reader,
        "movie_writer": mock_movie_writer,
        "serie_reader": mock_serie_reader,
        "serie_writer": mock_serie_writer,
        "metadata": mock_metadata,
        "poster": mock_poster,
        "parser": mock_parser,
    }


@contextmanager
def _executing_context():
    """Parcheos comunes para execute(): sleep, fs y helpers."""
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
            return_value=12345,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.basename",
            side_effect=lambda p: p.split("/")[-1],
        ),
    ):
        yield


def test_use_case_initializa_con_puertos():
    mock_movie_reader = Mock(spec=["search", "list_all"])
    mock_movie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    mock_serie_reader = Mock(spec=["search", "list_all"])
    mock_serie_writer = Mock(spec=["save", "update", "delete", "rollback"])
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
        movies_folder=TEST_MOVIES_FOLDER,
        series_folder=TEST_SERIES_FOLDER,
    )

    assert use_case._movie_reader == mock_movie_reader
    assert use_case._movie_writer == mock_movie_writer
    assert use_case._serie_reader == mock_serie_reader
    assert use_case._serie_writer == mock_serie_writer
    assert use_case._metadata == mock_metadata
    assert use_case._poster == mock_poster
    assert use_case._parser == mock_parser


def test_sync_result_dict_structure():
    result = SyncResult()
    data = result.dict()

    assert set(data.keys()) == {
        "processed",
        "created",
        "updated",
        "skipped",
        "deleted",
        "errors",
        "imdb_success",
        "imdb_failures",
    }
    assert data["processed"] == 0
    assert data["created"] == 0
    assert data["updated"] == 0
    assert data["skipped"] == 0
    assert data["deleted"] == 0
    assert data["errors"] == []
    assert data["imdb_success"] == 0
    assert data["imdb_failures"] == 0


@pytest.mark.asyncio
async def test_execute_nueva_pelicula_con_imdb_created_e_imdb_success():
    """1. Película nueva con metadata de IMDb: created++, imdb_success++."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/action/movie1.mp4"]
    mocks["movie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.processed == 1
    assert result.created == 1
    assert result.imdb_success == 1
    assert result.imdb_failures == 0
    mocks["movie_writer"].save.assert_called_once()
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert isinstance(saved, Movie)
    assert saved.title == "Test Movie"
    assert saved.metadata_source == "imdb"
    assert saved.imdb_id == "tt1234567"
    assert saved.plot == "A test plot."
    assert saved.genre == "Action"
    assert saved.size == 12345
    mocks["metadata"].fetch_metadata.assert_called_once()
    kw = mocks["metadata"].fetch_metadata.call_args.kwargs
    assert kw["title"] == "Test Movie"
    assert kw["media_type"] == "movie"
    mocks["poster"].download_and_convert_to_avif.assert_called_once()


@pytest.mark.asyncio
async def test_execute_nueva_pelicula_sin_imdb_creada_local_e_imdb_failures():
    """2. Película nueva sin IMDb (metadata=None): creada como local, imdb_failures++."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/movie2.mp4"]
    mocks["movie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = None
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.created == 1
    assert result.processed == 1
    assert result.imdb_failures == 1
    assert result.imdb_success == 0
    mocks["movie_writer"].save.assert_called_once()
    saved = mocks["movie_writer"].save.call_args[0][0]
    assert saved.metadata_source == "local"
    assert saved.imdb_id is None
    assert saved.plot is None
    assert saved.thumbnail is None
    mocks["poster"].download_and_convert_to_avif.assert_not_called()


@pytest.mark.asyncio
async def test_execute_pelicula_existente_por_filename_skipped():
    """3. Película ya existente por filename: skipped++, sin llamar a IMDb."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/existing.mp4"]
    existing = Mock(filename="existing.mp4", path="/test/movies/existing.mp4")
    mocks["movie_reader"].search.return_value = [existing]
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.skipped == 1
    assert result.created == 0
    assert result.imdb_success == 0
    assert result.imdb_failures == 0
    mocks["movie_writer"].save.assert_not_called()
    mocks["metadata"].fetch_metadata.assert_not_called()


@pytest.mark.asyncio
async def test_execute_backfill_pelicula_existente_updated():
    """4. Película existente con imdb_id y plot None: se enriquece, updated++."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/existing.mp4"]
    existing = Movie(
        title="Existing",
        imdb_id="tt123",
        plot=None,
        genre=None,
        path="/test/movies/existing.mp4",
        filename="existing.mp4",
    )
    mocks["movie_reader"].search.return_value = [existing]
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.updated == 1
    assert result.imdb_success == 1
    assert result.created == 0
    mocks["movie_writer"].update.assert_called_once_with(existing)
    assert existing.metadata_source == "imdb"
    assert existing.plot == "A test plot."
    kw = mocks["metadata"].fetch_metadata.call_args.kwargs
    assert kw["title"] == "Existing"
    assert kw["imdb_id"] == "tt123"
    assert kw["media_type"] == "movie"


@pytest.mark.asyncio
async def test_execute_integrity_error_skipped_error_registrado():
    """5. IntegrityError: skipped++, error registrado, sin rollback."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/movie3.mp4"]
    mocks["movie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB
    mocks["movie_writer"].save.side_effect = IntegrityError(
        "stmt", {}, Exception("dup")
    )
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.skipped == 1
    assert result.created == 0
    assert len(result.errors) == 1
    assert result.errors[0]["file"] == "/test/movies/movie3.mp4"
    # Se limpia la sesión/repositorio tras conflicto para permitir continuar.
    mocks["movie_writer"].rollback.assert_called_once()


@pytest.mark.asyncio
async def test_excepcion_generica_rollback_error_registrado():
    """6. Excepción genérica: rollback, error registrado."""
    use_case, mocks = _make_use_case()
    movie_files = ["/test/movies/movie4.mp4"]
    mocks["movie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB
    mocks["movie_writer"].save.side_effect = ValueError("boom")
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: movie_files if base == TEST_MOVIES_FOLDER else []
    )

    with _executing_context():
        result = await use_case.execute()

    assert len(result.errors) == 1
    assert result.errors[0]["file"] == "/test/movies/movie4.mp4"
    mocks["movie_writer"].rollback.assert_called_once()
    assert result.created == 0


@pytest.mark.asyncio
async def test_sync_single_movie_fetch_metadata_media_type_movie():
    """7. _sync_single_movie llama fetch_metadata con media_type="movie"."""
    use_case, mocks = _make_use_case()
    mocks["movie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB

    with _executing_context():
        await use_case._sync_single_movie("/test/movies/movie.mp4", SyncResult())

    mocks["metadata"].fetch_metadata.assert_called_once()
    kw = mocks["metadata"].fetch_metadata.call_args.kwargs
    assert kw["title"] == "Test Movie"
    assert kw["media_type"] == "movie"
    mocks["movie_writer"].save.assert_called_once()


@pytest.mark.asyncio
async def test_remove_orphan_movies_elimina_archivo_inexistente_deleted():
    """8. _remove_orphan_movies elimina película cuyo archivo no existe: deleted++."""
    use_case, mocks = _make_use_case()
    huerfana = Mock(id="h-1", title="Huerfana", path="/test/movies/borrada.mp4")
    vigente = Mock(id="v-1", title="Vigente", path="/test/movies/vigente.mp4")
    mocks["movie_reader"].list_all.return_value = [huerfana, vigente]

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p != "/test/movies/borrada.mp4",
    ):
        await use_case._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with("h-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_series_elimina_archivo_inexistente_deleted():
    """9. _remove_orphan_series elimina serie cuyo archivo no existe: deleted++."""
    use_case, mocks = _make_use_case()
    huerfana = Mock(id="h-1", name="Huerfana", path="/test/series/borrada/ep.mp4")
    vigente = Mock(id="v-1", name="Vigente", path="/test/series/vigente/ep.mp4")
    mocks["serie_reader"].list_all.return_value = [huerfana, vigente]

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p != "/test/series/borrada/ep.mp4",
    ):
        await use_case._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_called_once_with("h-1")
    assert result.deleted == 1


def test_find_all_video_files_solo_subcarpetas_y_extensiones_video():
    """10. _find_all_video_files retorna archivos de subcarpetas, ignora raíz y no-video."""
    use_case, _ = _make_use_case()
    walk_return = [
        ("/test/movies", ["action", "comedia"], ["root_video.mp4", "readme.txt"]),
        ("/test/movies/action", [], ["movie1.mp4", "movie2.mkv", "notes.txt"]),
        ("/test/movies/comedia", [], ["movie3.avi"]),
    ]
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.walk",
            return_value=iter(walk_return),
        ),
    ):
        files = use_case._find_all_video_files("/test/movies")

    assert files == [
        "/test/movies/action/movie1.mp4",
        "/test/movies/action/movie2.mkv",
        "/test/movies/comedia/movie3.avi",
    ]


@pytest.mark.parametrize(
    "filename,expected",
    [
        ("movie.mp4", True),
        ("movie.mkv", True),
        ("movie.avi", True),
        ("movie.m4v", True),
        ("movie.wmv", True),
        ("movie.flv", True),
        ("movie.webm", True),
        ("movie.MP4", True),
        ("movie.MkV", True),
        ("movie.txt", False),
        ("movie.jpg", False),
        ("movie", False),
    ],
)
def test_is_video_file_por_extension(filename, expected):
    """11. _is_video_file True/False por extensión."""
    assert SyncCatalogUseCase._is_video_file(filename) is expected


def test_extract_category_from_path_retorna_carpeta_padre_o_none():
    """12. _extract_category_from_path retorna carpeta padre o None."""
    use_case, _ = _make_use_case()
    cat = use_case._extract_category_from_path("/test/movies/action/movie.mp4")
    assert cat == "action"

    cat = use_case._extract_category_from_path("/test/movies/movie.mp4")
    assert cat is None


@pytest.mark.asyncio
async def test_sync_single_serie_crea_serie_con_episodios():
    """13. _sync_single_serie crea serie con episodios cuando no existe."""
    use_case, mocks = _make_use_case()
    episode_files = [
        "/test/series/SerieName/S01/SerieName-S01E01.mkv",
        "/test/series/SerieName/S01/SerieName-S01E02.mkv",
        "/test/series/SerieName/S02/SerieName-S02E01.mkv",
    ]
    mocks["serie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB_SERIE
    mocks["parser"].parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="SerieName"),
        Mock(season=1, episode=2, serie_title="SerieName"),
        Mock(season=2, episode=1, serie_title="SerieName"),
    ]

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.basename",
        side_effect=lambda p: p.split("/")[-1],
    ):
        await use_case._sync_single_serie("SerieName", episode_files, result)

    mocks["serie_writer"].save.assert_called_once()
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert isinstance(saved, Serie)
    assert saved.name == "SerieName"
    assert saved.total_seasons == 2
    assert len(saved.episodes) == 3
    assert all(isinstance(ep, Episode) for ep in saved.episodes)
    assert saved.episodes[0].season == 1
    assert saved.episodes[0].episode_number == 1
    assert saved.episodes[0].path == "/test/series/SerieName/S01/SerieName-S01E01.mkv"
    assert result.created == 1
    kw = mocks["metadata"].fetch_metadata.call_args.kwargs
    assert kw["title"] == "SerieName"
    assert kw["media_type"] == "serie"


@pytest.mark.asyncio
async def test_sync_single_serie_existente_no_guarda_duplicado():
    """14. _sync_single_serie salta serie existente (no guarda duplicado)."""
    use_case, mocks = _make_use_case()
    episode_files = ["/test/series/Existing/S01/Existing-S01E01.mkv"]
    existente = Serie(
        name="Existing",
        episodes=[
            Episode(
                season=1, episode_number=1, title="Existing", path="x", filename="x.mkv"
            )
        ],
    )
    mocks["serie_reader"].search.return_value = [existente]
    mocks["parser"].parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="Existing"
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.basename",
        side_effect=lambda p: p.split("/")[-1],
    ):
        await use_case._sync_single_serie("Existing", episode_files, result)

    mocks["serie_writer"].save.assert_not_called()
    mocks["serie_writer"].update.assert_not_called()
    assert result.created == 0


@pytest.mark.asyncio
async def test_execute_procesa_series_procesado_suma_archivos():
    """15. execute procesa series: processed += len(serie_files)."""
    use_case, mocks = _make_use_case()
    movie_files = []
    serie_files = [
        "/test/series/SerieA/S01/SerieA-S01E01.mkv",
        "/test/series/SerieB/S01/SerieB-S01E01.mkv",
    ]
    mocks["movie_reader"].search.return_value = []
    mocks["serie_reader"].search.return_value = []
    mocks["metadata"].fetch_metadata.return_value = METADATA_IMDB_SERIE
    mocks["parser"].parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="SerieA"),
        Mock(season=1, episode=1, serie_title="SerieB"),
    ]
    mocks["parser"].parse_movie.return_value.title = "x"
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: (
            movie_files if base == TEST_MOVIES_FOLDER else serie_files
        )
    )

    with _executing_context():
        result = await use_case.execute()

    assert result.processed == 2
    assert result.created == 2
    assert mocks["serie_writer"].save.call_count == 2


@pytest.mark.asyncio
async def test_execute_no_elimina_peliculas_si_el_barrido_no_encuentra_archivos():
    """Si la raíz de películas está vacía o mal montada, no se borra el catálogo."""
    use_case, mocks = _make_use_case()
    pelicula = Mock(id="m-1", title="Pelicula", path="/test/movies/pelicula.mp4")
    mocks["movie_reader"].list_all.return_value = [pelicula]
    use_case._find_all_video_files = Mock(return_value=[])

    with (
        _executing_context(),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
    ):
        result = await use_case.execute()

    assert result.deleted == 0
    mocks["movie_writer"].delete.assert_not_called()


@pytest.mark.asyncio
async def test_execute_no_elimina_series_si_el_barrido_no_encuentra_archivos():
    """Si la raíz de series está vacía o mal montada, no se borra el catálogo."""
    use_case, mocks = _make_use_case()
    serie = Mock(id="s-1", name="Serie", path="/test/series/serie/ep1.mp4")
    mocks["serie_reader"].list_all.return_value = [serie]
    use_case._find_all_video_files = Mock(return_value=[])

    with (
        _executing_context(),
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
    ):
        result = await use_case.execute()

    assert result.deleted == 0
    mocks["serie_writer"].delete.assert_not_called()
