"""Caracterización: comportamiento de execute() en SyncCatalogUseCase.

Tests escritos ANTES de cualquier descomposición de la orquestación residual.
Deben seguir pasando idénticos tras la extracción de colaboradores internos.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from tests.support.catalog_readers import cargar, lector_peliculas, lector_series
from src.shared.adapters.local_file_system import LocalFileSystem


def _make_use_case(**overrides):
    """Construye SyncCatalogUseCase con mocks mínimos para tests de execute()."""
    movie_reader = overrides.get("movie_reader") or lector_peliculas()
    if "movie_reader" not in overrides:
        cargar(movie_reader, [])
        cargar(movie_reader, [])

    movie_writer = overrides.get("movie_writer") or Mock(
        spec=["save", "update", "delete", "rollback"]
    )

    serie_reader = overrides.get("serie_reader") or lector_series()
    if "serie_reader" not in overrides:
        cargar(serie_reader, [])
        cargar(serie_reader, [])

    serie_writer = overrides.get("serie_writer") or Mock(
        spec=["save", "update", "delete", "rollback"]
    )

    unit_of_work = overrides.get("unit_of_work") or Mock()

    metadata = overrides.get("metadata_provider") or AsyncMock()

    poster = overrides.get("poster_service") or Mock(
        spec=["download_and_convert_to_avif"]
    )
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)

    parser = overrides.get("parser") or Mock(spec=MediaFilenameParser)
    if "parser" not in overrides:
        parser.parse_movie.return_value.title = "x"
        parser.parse_movie.return_value.year = None
        parser.parse_movie.return_value.is_optimized = False
        parser.parse_episode.side_effect = lambda fn: Mock(
            season=1, episode=1, serie_title="Test Serie"
        )

    use_case = SyncCatalogUseCase(
        unit_of_work=unit_of_work,
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=parser,
        movies_folder="/movies",
        series_folder="/series",
        catalog_cache=overrides.get("catalog_cache"), files=LocalFileSystem())

    # Aislar del FS real: no archivos por defecto
    use_case._find_all_video_files = Mock(return_value=[])

    mocks = {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "serie_reader": serie_reader,
        "serie_writer": serie_writer,
        "metadata": metadata,
        "poster": poster,
        "parser": parser,
        "uow": unit_of_work,
    }
    return use_case, mocks


# =====================================================================
# FLUJO BÁSICO Y ORDEN DE OPERACIONES
# =====================================================================


@pytest.mark.asyncio
async def test_execute_orden_operaciones_completo():
    """execute() ejecuta en orden: backfill, movies, series, orphan cleanup, cache."""
    call_order = []

    uc, _mocks = _make_use_case()

    # Mock processors para capturar orden
    uc._backfill_local_metadata = AsyncMock(
        side_effect=lambda r: call_order.append("backfill")
    )
    uc._sync_single_movie = AsyncMock(
        side_effect=lambda f, r: call_order.append(f"movie:{f}")
    )
    uc._sync_single_serie = AsyncMock(
        side_effect=lambda n, f, r: call_order.append(f"serie:{n}")
    )
    uc._remove_orphan_movies = AsyncMock(
        side_effect=lambda r: call_order.append("orphan_movies")
    )
    uc._remove_orphan_series = AsyncMock(
        side_effect=lambda r: call_order.append("orphan_series")
    )
    uc._invalidate_catalog_cache = Mock(side_effect=lambda: call_order.append("cache"))
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4", "/movies/m2.mp4"],
            ["/series/s1/S01E01.mp4", "/series/s1/S01E02.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": ["/series/s1/S01E01.mp4", "/series/s1/S01E02.mp4"],
        }
    )

    result = await uc.execute()

    expected = [
        "backfill",
        "movie:/movies/m1.mp4",
        "movie:/movies/m2.mp4",
        "serie:s1",
        "orphan_movies",
        "orphan_series",
        "cache",
    ]
    assert call_order == expected
    assert result.processed == 4  # 2 movies + 2 series episodes


@pytest.mark.asyncio
async def test_execute_sin_archivos_no_ejecuta_sync_ni_orphan():
    """Si no hay archivos, no llama a sync_single_* ni a orphan cleanup."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(return_value=[])

    result = await uc.execute()

    uc._sync_single_movie.assert_not_called()
    uc._sync_single_serie.assert_not_called()
    uc._remove_orphan_movies.assert_not_called()
    uc._remove_orphan_series.assert_not_called()
    assert result.processed == 0


@pytest.mark.asyncio
async def test_execute_solo_peliculas_sin_series():
    """Solo películas: sync_single_movie llamado, sync_single_serie no, orphan movies sí, series no."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4"],
            [],  # series vacía
        ]
    )

    result = await uc.execute()

    uc._sync_single_movie.assert_called_once_with("/movies/m1.mp4", result)
    uc._sync_single_serie.assert_not_called()
    uc._remove_orphan_movies.assert_called_once()
    uc._remove_orphan_series.assert_not_called()
    assert result.processed == 1


@pytest.mark.asyncio
async def test_execute_solo_series_sin_peliculas():
    """Solo series: sync_single_serie llamado, sync_single_movie no, orphan series sí, movies no."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            [],  # movies vacía
            ["/series/s1/S01E01.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": ["/series/s1/S01E01.mp4"],
        }
    )

    result = await uc.execute()

    uc._sync_single_movie.assert_not_called()
    uc._sync_single_serie.assert_called_once()
    uc._remove_orphan_movies.assert_not_called()
    uc._remove_orphan_series.assert_called_once()
    assert result.processed == 1


# =====================================================================
# BARRIDO Y DISCOVERY DE ARCHIVOS
# =====================================================================


@pytest.mark.asyncio
async def test_execute_barrido_peliculas_procesa_cada_archivo():
    """Cada archivo de película se procesa individualmente."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/a.mp4", "/movies/b.mp4", "/movies/c.mp4"],
            [],
        ]
    )

    await uc.execute()

    assert uc._sync_single_movie.call_count == 3
    assert uc._sync_single_movie.call_args_list[0][0][0] == "/movies/a.mp4"
    assert uc._sync_single_movie.call_args_list[1][0][0] == "/movies/b.mp4"
    assert uc._sync_single_movie.call_args_list[2][0][0] == "/movies/c.mp4"


@pytest.mark.asyncio
async def test_execute_barrido_series_agrupa_por_serie():
    """Archivos de series se agrupan por nombre de serie antes de sincronizar."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            [],
            [
                "/series/SerieA/S01/E01.mp4",
                "/series/SerieA/S01/E02.mp4",
                "/series/SerieB/S01/E01.mp4",
            ],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "SerieA": [
                "/series/SerieA/S01/E01.mp4",
                "/series/SerieA/S01/E02.mp4",
            ],
            "SerieB": [
                "/series/SerieB/S01/E01.mp4",
            ],
        }
    )

    await uc.execute()

    assert uc._sync_single_serie.call_count == 2
    # Orden de iteración de dict (Python 3.7+ preserva inserción)
    calls = uc._sync_single_serie.call_args_list
    assert calls[0][0][0] == "SerieA"
    assert calls[0][0][1] == [
        "/series/SerieA/S01/E01.mp4",
        "/series/SerieA/S01/E02.mp4",
    ]
    assert calls[1][0][0] == "SerieB"
    assert calls[1][0][1] == ["/series/SerieB/S01/E01.mp4"]


@pytest.mark.asyncio
async def test_execute_contador_processed_suma_todos_los_archivos():
    """result.processed suma archivos de películas + episodios de series."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4", "/movies/m2.mp4"],
            ["/series/s1/E01.mp4", "/series/s1/E02.mp4", "/series/s1/E03.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": [
                "/series/s1/E01.mp4",
                "/series/s1/E02.mp4",
                "/series/s1/E03.mp4",
            ],
        }
    )

    result = await uc.execute()

    assert result.processed == 5  # 2 movies + 3 episodes


# =====================================================================
# SINCRONIZACIÓN DE PELÍCULAS - COMPORTAMIENTO
# =====================================================================


@pytest.mark.asyncio
async def test_execute_error_en_pelicula_no_rompe_bucle():
    """Excepción en _sync_single_movie: logea, guarda error, rollback, continúa con siguiente."""
    uc, mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock(
        side_effect=[
            Exception("Error movie 1"),
            None,  # segunda película OK
        ]
    )
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4", "/movies/m2.mp4"],
            [],
        ]
    )

    result = await uc.execute()

    assert uc._sync_single_movie.call_count == 2
    assert len(result.errors) == 1
    assert result.errors[0]["file"] == "/movies/m1.mp4"
    assert "Error movie 1" in result.errors[0]["error"]
    mocks["uow"].rollback.assert_called_once()


@pytest.mark.asyncio
async def test_execute_error_integridad_pelicula_rollback():
    """Error de integridad en película: detecta y hace rollback."""
    uc, mocks = _make_use_case()

    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock(
        side_effect=[
            Exception("IntegrityError: duplicate key"),
            None,
        ]
    )
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4", "/movies/m2.mp4"],
            [],
        ]
    )

    # Patch _is_integrity_conflict para detectar este error
    with patch.object(SyncCatalogUseCase, "_is_integrity_conflict", return_value=True):
        result = await uc.execute()

    assert len(result.errors) == 1
    mocks["uow"].rollback.assert_called_once()


@pytest.mark.asyncio
async def test_execute_error_no_integridad_tambien_rollback():
    """Error no de integridad en película: también hace rollback (comportamiento actual)."""
    uc, mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock(side_effect=Exception("Random error"))
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    call_count = [0]

    def find_files_side_effect(base):
        call_count[0] += 1
        if call_count[0] % 2 == 1:  # first call
            return ["/movies/m1.mp4"]
        else:  # second call
            return []

    uc._find_all_video_files = Mock(side_effect=find_files_side_effect)

    result = await uc.execute()

    assert len(result.errors) == 1
    mocks["uow"].rollback.assert_called_once()


# =====================================================================
# SINCRONIZACIÓN DE SERIES - COMPORTAMIENTO
# =====================================================================


@pytest.mark.asyncio
async def test_execute_error_en_serie_no_rompe_bucle():
    """Excepción en _sync_single_serie: logea, guarda error, rollback, continúa."""
    uc, mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock(
        side_effect=[
            Exception("Error serie 1"),
            None,  # segunda serie OK
        ]
    )
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            [],
            [
                "/series/s1/E01.mp4",
                "/series/s2/E01.mp4",
            ],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": ["/series/s1/E01.mp4"],
            "s2": ["/series/s2/E01.mp4"],
        }
    )

    result = await uc.execute()

    assert uc._sync_single_serie.call_count == 2
    assert len(result.errors) == 1
    assert result.errors[0]["file"] == "s1"
    assert "Error serie 1" in result.errors[0]["error"]
    mocks["uow"].rollback.assert_called_once()


@pytest.mark.asyncio
async def test_execute_error_integridad_serie_rollback():
    """Error de integridad en serie: rollback de la unidad de trabajo."""
    uc, mocks = _make_use_case()

    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock(side_effect=Exception("IntegrityError"))
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            [],
            ["/series/s1/E01.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": ["/series/s1/E01.mp4"],
        }
    )

    with patch.object(SyncCatalogUseCase, "_is_integrity_conflict", return_value=True):
        result = await uc.execute()

    assert len(result.errors) == 1
    mocks["uow"].rollback.assert_called_once()


# =====================================================================
# LIMPIEZA DE HUÉRFANOS - SAFETY GUARDS
# =====================================================================


@pytest.mark.asyncio
async def test_execute_orphan_movies_solo_si_hay_archivos_peliculas():
    """_remove_orphan_movies solo se llama si movie_files no está vacío (safety guard)."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            [],  # movies vacío -> NO se llama orphan movies
            ["/series/s1/E01.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(return_value={"s1": ["/series/s1/E01.mp4"]})

    with patch("src.catalog.application.use_cases.sync_catalog.logger") as mock_logger:
        await uc.execute()

    uc._remove_orphan_movies.assert_not_called()
    # Check if warning was called with the expected message
    warning_calls = [call[0][0] for call in mock_logger.warning.call_args_list]
    assert any("Barrido de películas sin archivos" in call for call in warning_calls)


@pytest.mark.asyncio
async def test_execute_orphan_series_solo_si_hay_archivos_series():
    """_remove_orphan_series solo se llama si serie_files no está vacío (safety guard)."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4"],
            [],  # series vacío -> NO se llama orphan series
        ]
    )

    with patch("src.catalog.application.use_cases.sync_catalog.logger") as mock_logger:
        await uc.execute()

    uc._remove_orphan_series.assert_not_called()
    warning_calls = [call[0][0] for call in mock_logger.warning.call_args_list]
    assert any("Barrido de series sin archivos" in call for call in warning_calls)


@pytest.mark.asyncio
async def test_execute_orphan_movies_y_series_independientes():
    """Orphan cleanup de movies y series son independientes: cada uno con su guard."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    # movies tiene archivos, series no
    call_count = [0]

    def find_files_side_effect(base):
        call_count[0] += 1
        if call_count[0] % 2 == 1:  # first call
            return ["/movies/m1.mp4"]
        else:  # second call
            return []

    uc._find_all_video_files = Mock(side_effect=find_files_side_effect)

    with patch("src.catalog.application.use_cases.sync_catalog.logger") as mock_logger:
        await uc.execute()

    uc._remove_orphan_movies.assert_called_once()
    uc._remove_orphan_series.assert_not_called()
    warning_calls = [call[0][0] for call in mock_logger.warning.call_args_list]
    assert any("Barrido de series sin archivos" in call for call in warning_calls)


# =====================================================================
# CACHÉ Y RESULTADOS
# =====================================================================


@pytest.mark.asyncio
async def test_execute_invalida_cache_si_existe():
    """_invalidate_catalog_cache se llama si hay cache configurado."""
    cache = Mock()
    uc, _mocks = _make_use_case(catalog_cache=cache)

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    # Don't mock _invalidate_catalog_cache - let real method run
    uc._find_all_video_files = Mock(return_value=[])

    await uc.execute()

    cache.invalidate_all.assert_called_once()


@pytest.mark.asyncio
async def test_execute_no_invalida_cache_si_none():
    """_invalidate_catalog_cache no falla si cache es None."""
    uc, _mocks = _make_use_case(catalog_cache=None)

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._find_all_video_files = Mock(return_value=[])

    # No debe lanzar excepción
    result = await uc.execute()
    assert isinstance(result, SyncResult)


@pytest.mark.asyncio
async def test_execute_error_en_cache_no_rompe():
    """Excepción en cache.invalidate_all se logea y no rompe el flujo."""
    cache = Mock()
    cache.invalidate_all.side_effect = Exception("Cache error")
    uc, _mocks = _make_use_case(catalog_cache=cache)

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    # Don't mock _invalidate_catalog_cache - let real method run
    uc._find_all_video_files = Mock(return_value=[])

    with patch(
        "src.catalog.application.services.cache_invalidator.logger"
    ) as mock_logger:
        await uc.execute()

    warning_calls = [call[0][0] for call in mock_logger.warning.call_args_list]
    assert any("No se pudo invalidar la caché" in call for call in warning_calls)


@pytest.mark.asyncio
async def test_execute_resultado_agrega_contadores():
    """SyncResult acumula processed, created, updated, skipped, deleted, errors."""
    uc, mocks = _make_use_case()

    # Configurar mocks para simular resultados
    mocks["movie_writer"].save.return_value = None
    mocks["movie_writer"].update.return_value = None
    mocks["serie_writer"].save.return_value = None
    mocks["serie_writer"].update.return_value = None

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4"],
            ["/series/s1/E01.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(return_value={"s1": ["/series/s1/E01.mp4"]})

    result = await uc.execute()

    assert hasattr(result, "processed")
    assert hasattr(result, "created")
    assert hasattr(result, "updated")
    assert hasattr(result, "skipped")
    assert hasattr(result, "deleted")
    assert hasattr(result, "errors")
    assert hasattr(result, "imdb_success")
    assert hasattr(result, "imdb_failures")


# =====================================================================
# BACKFILL DE METADATOS LOCALES
# =====================================================================


@pytest.mark.asyncio
async def test_execute_backfill_se_ejecuta_primero():
    """_backfill_local_metadata se ejecuta antes que cualquier otra cosa."""
    call_order = []
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock(
        side_effect=lambda r: call_order.append("backfill")
    )
    uc._sync_single_movie = AsyncMock(
        side_effect=lambda f, r: call_order.append("movie")
    )
    uc._sync_single_serie = AsyncMock(
        side_effect=lambda n, f, r: call_order.append("serie")
    )
    uc._remove_orphan_movies = AsyncMock(
        side_effect=lambda r: call_order.append("orphan")
    )
    uc._invalidate_catalog_cache = Mock(side_effect=lambda: call_order.append("cache"))
    uc._find_all_video_files = Mock(side_effect=[["/movies/m1.mp4"], []])

    await uc.execute()

    assert call_order[0] == "backfill"


@pytest.mark.asyncio
async def test_execute_error_en_backfill_no_rompe():
    """Excepción en backfill se propaga (comportamiento actual: no se captura en execute)."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock(side_effect=Exception("Backfill error"))
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(return_value=[])

    with pytest.raises(Exception, match="Backfill error"):
        await uc.execute()

    uc._sync_single_movie.assert_not_called()


# =====================================================================
# MONKEYPATCH SEAMS - COMPATIBILIDAD
# =====================================================================


@pytest.mark.asyncio
async def test_execute_monkeypatch_backfill_instance_method():
    """_backfill_local_metadata como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []
    uc._backfill_local_metadata = AsyncMock(
        side_effect=lambda r: called.append("backfill")
    )
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(return_value=[])

    await uc.execute()

    assert "backfill" in called


@pytest.mark.asyncio
async def test_execute_monkeypatch_sync_single_movie_instance_method():
    """_sync_single_movie como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []
    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock(side_effect=lambda f, r: called.append(f))
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(side_effect=[["/movies/m1.mp4"], []])

    await uc.execute()

    assert "/movies/m1.mp4" in called


@pytest.mark.asyncio
async def test_execute_monkeypatch_sync_single_serie_instance_method():
    """_sync_single_serie como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []
    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock(side_effect=lambda n, f, r: called.append(n))
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(side_effect=[[], ["/series/s1/E01.mp4"]])
    uc._group_episode_files_by_serie = Mock(return_value={"s1": ["/series/s1/E01.mp4"]})

    await uc.execute()

    assert "s1" in called


@pytest.mark.asyncio
async def test_execute_monkeypatch_find_all_video_files_instance_method():
    """_find_all_video_files como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    uc._find_all_video_files = Mock(return_value=["/custom/movie.mp4"])
    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()

    await uc.execute()

    uc._find_all_video_files.assert_called()


@pytest.mark.asyncio
async def test_execute_monkeypatch_invalidate_cache_instance_method():
    """_invalidate_catalog_cache como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []
    uc._invalidate_catalog_cache = Mock(side_effect=lambda: called.append("cache"))
    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._find_all_video_files = Mock(return_value=[])

    await uc.execute()

    assert "cache" in called


# =====================================================================
# EDGE CASES Y FLUJOS MIXTOS
# =====================================================================


@pytest.mark.asyncio
async def test_execute_flujo_mixto_peliculas_series_con_errores():
    """Flujo completo con películas y series, algunos errores, limpieza al final."""
    uc, _mocks = _make_use_case()

    # Primera película falla, segunda OK
    uc._sync_single_movie = AsyncMock(
        side_effect=[
            Exception("Movie error"),
            None,
        ]
    )
    # Primera serie falla, segunda OK
    uc._sync_single_serie = AsyncMock(
        side_effect=[
            Exception("Serie error"),
            None,
        ]
    )

    uc._backfill_local_metadata = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m1.mp4", "/movies/m2.mp4"],
            ["/series/s1/E01.mp4", "/series/s2/E01.mp4"],
        ]
    )
    uc._group_episode_files_by_serie = Mock(
        return_value={
            "s1": ["/series/s1/E01.mp4"],
            "s2": ["/series/s2/E01.mp4"],
        }
    )

    result = await uc.execute()

    assert uc._sync_single_movie.call_count == 2
    assert uc._sync_single_serie.call_count == 2
    assert len(result.errors) == 2
    assert result.errors[0]["file"] == "/movies/m1.mp4"
    assert result.errors[1]["file"] == "s1"
    assert result.processed == 4
    uc._remove_orphan_movies.assert_called_once()
    uc._remove_orphan_series.assert_called_once()


@pytest.mark.asyncio
async def test_execute_series_sin_episodios_no_llama_sync():
    """Si grupo de serie está vacío o no hay archivos, no llama a sync_single_serie."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    uc._find_all_video_files = Mock(side_effect=[[], []])
    uc._group_episode_files_by_serie = Mock(return_value={})

    await uc.execute()

    uc._sync_single_serie.assert_not_called()


@pytest.mark.asyncio
async def test_execute_dos_ejecuciones_consecutivas_idempotente():
    """Dos execute() consecutivas: segunda no debe fallar ni duplicar comportamiento inesperado."""
    uc, _mocks = _make_use_case()

    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._remove_orphan_movies = AsyncMock()
    uc._remove_orphan_series = AsyncMock()
    uc._invalidate_catalog_cache = Mock()
    call_count = [0]

    def find_files_side_effect(base):
        call_count[0] += 1
        if call_count[0] % 2 == 1:  # first call
            return ["/movies/m1.mp4"]
        else:  # second call
            return []

    uc._find_all_video_files = Mock(side_effect=find_files_side_effect)

    result1 = await uc.execute()
    result2 = await uc.execute()

    # Ambas deben completarse sin error
    assert isinstance(result1, SyncResult)
    assert isinstance(result2, SyncResult)
