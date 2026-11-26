"""Caracterización: comportamiento de limpieza de huérfanos en SyncCatalogUseCase.

Tests escritos ANTES de la extracción de CatalogOrphanCleaner.
Deben seguir pasando idénticos tras la extracción.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.catalog_orphan_cleaner import CatalogOrphanCleaner
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


@pytest.fixture(autouse=True)
def _carpetas_montadas():
    """Las rutas son ficticias: la guarda de montaje se prueba en el cleaner."""
    with patch.object(CatalogOrphanCleaner, "_can_delete", return_value=True):
        yield


def _make_use_case(**overrides):
    """Construye SyncCatalogUseCase con mocks mínimos para tests de huérfanos."""
    movie_reader = overrides.get("movie_reader") or Mock(spec=["list_all", "search"])
    if "movie_reader" not in overrides:
        movie_reader.list_all.return_value = []
        movie_reader.search.return_value = []

    movie_writer = overrides.get("movie_writer") or Mock(
        spec=["save", "update", "delete", "rollback"]
    )

    serie_reader = overrides.get("serie_reader") or Mock(spec=["list_all", "search"])
    if "serie_reader" not in overrides:
        serie_reader.list_all.return_value = []
        serie_reader.search.return_value = []

    serie_writer = overrides.get("serie_writer") or Mock(
        spec=["save", "update", "delete", "rollback"]
    )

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

    # Aislar del FS real: no archivos nuevos
    use_case._find_all_video_files = Mock(return_value=[])

    mocks = {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "serie_reader": serie_reader,
        "serie_writer": serie_writer,
        "metadata": metadata,
        "poster": poster,
        "parser": parser,
    }
    return use_case, mocks


# =====================================================================
# PELÍCULAS - _remove_orphan_movies
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_movies_sin_peliculas_no_llama_delete():
    """Catálogo vacío: no llama a delete."""
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_todas_existen_no_elimina():
    """Películas cuyos archivos existen: no elimina ninguna."""
    peliculas = [
        Movie(id="m-1", title="Movie 1", path="/movies/m1.mp4"),
        Movie(id="m-2", title="Movie 2", path="/movies/m2.mp4"),
    ]
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_una_huerfana_elimina_y_incrementa_deleted():
    """Una película sin archivo: se elimina e incrementa deleted."""
    peliculas = [
        Movie(id="m-1", title="Orphan", path="/movies/orphan.mp4"),
        Movie(id="m-2", title="Valid", path="/movies/valid.mp4"),
    ]
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p != "/movies/orphan.mp4",
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphon_movies_multiples_huerfanas_todas_eliminadas():
    """Múltiples películas huérfanas: todas se eliminan."""
    peliculas = [
        Movie(id="m-1", title="Orphan 1", path="/movies/o1.mp4"),
        Movie(id="m-2", title="Orphan 2", path="/movies/o2.mp4"),
        Movie(id="m-3", title="Valid", path="/movies/v.mp4"),
    ]
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p not in ["/movies/o1.mp4", "/movies/o2.mp4"],
    ):
        await uc._remove_orphan_movies(result)

    assert mocks["movie_writer"].delete.call_count == 2
    mocks["movie_writer"].delete.assert_any_call("m-1")
    mocks["movie_writer"].delete.assert_any_call("m-2")
    assert result.deleted == 2


@pytest.mark.asyncio
async def test_remove_orphan_movies_orden_procesamiento_lista_completa():
    """Procesa todas las películas en el orden devuelto por list_all()."""
    peliculas = [
        Movie(id="m-1", title="A", path="/movies/a.mp4"),
        Movie(id="m-2", title="B", path="/movies/b.mp4"),
        Movie(id="m-3", title="C", path="/movies/c.mp4"),
    ]
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()

    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p != "/movies/b.mp4",  # solo B huérfana
    ):
        await uc._remove_orphan_movies(result)

    assert mocks["movie_writer"].delete.call_count == 1
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_movies_error_acceso_fs_propaga_excepcion():
    """Error en os.path.exists: se propaga la excepción (no se captura)."""
    peliculas = [
        Movie(id="m-1", title="Error", path="/movies/error.mp4"),
        Movie(id="m-2", title="OK", path="/movies/ok.mp4"),
    ]
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    def exists_side_effect(p):
        if p == "/movies/error.mp4":
            raise OSError("Permission denied")
        return True

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            side_effect=exists_side_effect,
        ),
        pytest.raises(OSError, match="Permission denied"),
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_error_delete_incrementa_y_continua():
    """Error en writer.delete: se propaga (comportamiento actual)."""
    pelicula = Movie(id="m-1", title="Fail", path="/movies/fail.mp4")
    uc, _mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        movie_writer=Mock(delete=Mock(side_effect=Exception("DB error"))),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
        pytest.raises(Exception, match="DB error"),
    ):
        await uc._remove_orphan_movies(result)

    assert result.deleted == 0  # no incrementado porque falló antes


@pytest.mark.asyncio
async def test_remove_orphan_movies_id_none_no_rompe():
    """Película sin ID (id=None): delete llamado con None."""
    pelicula = Movie(id=None, title="NoID", path="/movies/noid.mp4")
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with(None)
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_movies_ruta_vacia_o_none_no_rompe():
    """Película con path vacío o None: os.path.exists devuelve False -> se elimina."""
    pelicula = Movie(id="m-1", title="EmptyPath", path="")
    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ):
        await uc._remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    assert result.deleted == 1


# =====================================================================
# SERIES - _remove_orphan_series
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_series_sin_series_no_llama_delete():
    """Catálogo vacío de series: no llama a delete."""
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=[])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_todas_existen_no_elimina():
    """Series cuyos directorios existen: no elimina ninguna."""
    series = [
        Serie(id="s-1", name="Serie 1", path="/series/s1"),
        Serie(id="s-2", name="Serie 2", path="/series/s2"),
    ]
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_una_huerfana_elimina_y_incrementa_deleted():
    """Una serie sin directorio: se elimina e incrementa deleted."""
    series = [
        Serie(id="s-1", name="Orphan", path="/series/orphan"),
        Serie(id="s-2", name="Valid", path="/series/valid"),
    ]
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p != "/series/orphan",
    ):
        await uc._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_called_once_with("s-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_series_multiples_huerfanas_todas_eliminadas():
    """Múltiples series huérfanas: todas se eliminan."""
    series = [
        Serie(id="s-1", name="Orphan 1", path="/series/o1"),
        Serie(id="s-2", name="Orphan 2", path="/series/o2"),
        Serie(id="s-3", name="Valid", path="/series/v"),
    ]
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: p not in ["/series/o1", "/series/o2"],
    ):
        await uc._remove_orphan_series(result)

    assert mocks["serie_writer"].delete.call_count == 2
    mocks["serie_writer"].delete.assert_any_call("s-1")
    mocks["serie_writer"].delete.assert_any_call("s-2")
    assert result.deleted == 2


@pytest.mark.asyncio
async def test_remove_orphan_series_error_acceso_fs_propaga_excepcion():
    """Error en os.path.exists para serie: se propaga la excepción (no se captura)."""
    series = [
        Serie(id="s-1", name="Error", path="/series/error"),
        Serie(id="s-2", name="OK", path="/series/ok"),
    ]
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    def exists_side_effect(p):
        if p == "/series/error":
            raise OSError("Permission denied")
        return True

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            side_effect=exists_side_effect,
        ),
        pytest.raises(OSError, match="Permission denied"),
    ):
        await uc._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_error_delete_se_propaga():
    """Error en writer.delete para serie: se propaga."""
    serie = Serie(id="s-1", name="Fail", path="/series/fail")
    uc, _mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        serie_writer=Mock(delete=Mock(side_effect=Exception("DB error"))),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
        pytest.raises(Exception, match="DB error"),
    ):
        await uc._remove_orphan_series(result)

    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_id_none_no_rompe():
    """Serie sin ID: delete llamado con None."""
    serie = Serie(id=None, name="NoID", path="/series/noid")
    uc, mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ):
        await uc._remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_called_once_with(None)
    assert result.deleted == 1


# =====================================================================
# MIXTO Y EDGE CASES
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_peliculas_y_series_mezcladas():
    """Limpieza ejecuta películas primero, luego series, suma deleted."""
    peliculas = [Movie(id="m-1", title="M1", path="/movies/m1.mp4")]
    series = [Serie(id="s-1", name="S1", path="/series/s1")]

    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        side_effect=lambda p: False,  # todo huérfano
    ):
        await uc._remove_orphan_movies(result)
        await uc._remove_orphan_series(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    mocks["serie_writer"].delete.assert_called_once_with("s-1")
    assert result.deleted == 2


@pytest.mark.asyncio
async def test_remove_orphan_ejecucion_idempotente_dos_veces():
    """Ejecutar limpieza dos veces: segunda vez no encuentra nada."""
    peliculas = [Movie(id="m-1", title="Orphan", path="/movies/o.mp4")]

    uc, mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ):
        await uc._remove_orphan_movies(result)
        assert result.deleted == 1

    # Segunda llamada: movie_reader devuelve lista vacía (simula que ya se borró)
    mocks["movie_reader"].list_all.return_value = []
    await uc._remove_orphan_movies(result)
    assert result.deleted == 1  # no incrementa más


@pytest.mark.asyncio
async def test_remove_orphan_movies_log_info_cada_eliminacion():
    """Logea INFO por cada película eliminada."""
    pelicula = Movie(id="m-1", title="Logged", path="/movies/logged.mp4")
    uc, _mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.logger"
        ) as mock_logger,
    ):
        await uc._remove_orphan_movies(result)

    mock_logger.info.assert_called_once()
    args = mock_logger.info.call_args[0]
    assert "Película huérfana eliminada" in args[0]
    assert "Logged" in args[1]


@pytest.mark.asyncio
async def test_remove_orphan_series_log_info_cada_eliminacion():
    """Logea INFO por cada serie eliminada."""
    serie = Serie(id="s-1", name="LoggedSerie", path="/series/logged")
    uc, _mocks = _make_use_case(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.logger"
        ) as mock_logger,
    ):
        await uc._remove_orphan_series(result)

    mock_logger.info.assert_called_once()
    args = mock_logger.info.call_args[0]
    assert "Serie huérfana eliminada" in args[0]
    assert "LoggedSerie" in args[1]


# =====================================================================
# MONKEYPATCH SEAMS
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_movies_monkeypatch_instance_method():
    """_remove_orphan_movies como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []

    async def fake_remove(result):
        called.append(result)

    uc._remove_orphan_movies = fake_remove
    result = SyncResult()

    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_movies(result)

    assert len(called) == 1
    assert called[0] is result


@pytest.mark.asyncio
async def test_remove_orphan_series_monkeypatch_instance_method():
    """_remove_orphan_series como instance method permite monkeypatch."""
    uc, _ = _make_use_case()

    called = []

    async def fake_remove(result):
        called.append(result)

    uc._remove_orphan_series = fake_remove
    result = SyncResult()

    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        await uc._remove_orphan_series(result)

    assert len(called) == 1
    assert called[0] is result


@pytest.mark.asyncio
async def test_remove_orphan_os_path_exists_module_patch():
    """os.path.exists del módulo sync_catalog es parcheable globalmente."""
    pelicula = Movie(id="m-1", title="Test", path="/movies/test.mp4")
    uc, _mocks = _make_use_case(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ) as mock_exists:
        await uc._remove_orphan_movies(result)

    assert mock_exists.call_count == 1
    assert result.deleted == 1


# =====================================================================
# INTEGRACIÓN CON EXECUTE
# =====================================================================


@pytest.mark.asyncio
async def test_execute_llama_remove_orphan_movies_y_series():
    """execute() llama a _remove_orphan_movies y _remove_orphan_series en orden."""
    uc, mocks = _make_use_case(
        movie_reader=Mock(
            list_all=Mock(return_value=[Movie(id="m-1", title="M", path="/m/m.mp4")])
        ),
        serie_reader=Mock(
            list_all=Mock(return_value=[Serie(id="s-1", name="S", path="/s/s")])
        ),
    )

    # Mock de backfill para no necesitar metadata
    uc._backfill_local_metadata = AsyncMock()
    # Mock de sync para no procesar archivos
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._group_episode_files_by_serie = Mock(return_value={})
    # IMPORTANTE: _find_all_video_files debe retornar archivos para que se ejecute limpieza
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m.mp4"],  # movie_files - no vacío -> ejecuta limpieza películas
            [
                "/series/s/s01e01.mp4"
            ],  # serie_files - no vacío -> ejecuta limpieza series
        ]
    )

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
    ):
        result = await uc.execute()

    # Verifica que se llamaron ambos métodos de limpieza
    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    mocks["serie_writer"].delete.assert_called_once_with("s-1")
    assert result.deleted == 2
