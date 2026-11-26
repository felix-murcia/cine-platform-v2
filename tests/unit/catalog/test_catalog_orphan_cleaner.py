"""Unit tests for CatalogOrphanCleaner collaborator."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.catalog_orphan_cleaner import CatalogOrphanCleaner
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)


def _make_cleaner(**overrides):
    movie_reader = overrides.get("movie_reader") or Mock(spec=IMovieReader)
    if "movie_reader" not in overrides:
        movie_reader.list_all.return_value = []

    movie_writer = overrides.get("movie_writer") or Mock(spec=IMovieWriter)

    serie_reader = overrides.get("serie_reader") or Mock(spec=ISerieReader)
    if "serie_reader" not in overrides:
        serie_reader.list_all.return_value = []

    serie_writer = overrides.get("serie_writer") or Mock(spec=ISerieWriter)

    cleaner = CatalogOrphanCleaner(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
    )
    return cleaner, {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "serie_reader": serie_reader,
        "serie_writer": serie_writer,
    }


# =====================================================================
# PELÍCULAS
# =====================================================================


def test_construction_injection():
    """Construcción con dependencias inyectadas."""
    cleaner, _ = _make_cleaner()
    assert cleaner._movie_reader is not None
    assert cleaner._movie_writer is not None
    assert cleaner._serie_reader is not None
    assert cleaner._serie_writer is not None


@pytest.mark.asyncio
async def test_remove_orphan_movies_sin_peliculas_no_llama_delete():
    """Catálogo vacío: no llama a delete."""
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=[])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=True,
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_todas_existen_no_elimina():
    """Películas cuyos archivos existen: no elimina ninguna."""
    peliculas = [
        Movie(id="m-1", title="Movie 1", path="/movies/m1.mp4"),
        Movie(id="m-2", title="Movie 2", path="/movies/m2.mp4"),
    ]
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=True,
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_una_huerfana_elimina():
    """Una película sin archivo: se elimina e incrementa deleted."""
    peliculas = [
        Movie(id="m-1", title="Orphan", path="/movies/orphan.mp4"),
        Movie(id="m-2", title="Valid", path="/movies/valid.mp4"),
    ]
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        side_effect=lambda p: p != "/movies/orphan.mp4",
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_movies_multiples_huerfanas():
    """Múltiples películas huérfanas: todas se eliminan."""
    peliculas = [
        Movie(id="m-1", title="Orphan 1", path="/movies/o1.mp4"),
        Movie(id="m-2", title="Orphan 2", path="/movies/o2.mp4"),
        Movie(id="m-3", title="Valid", path="/movies/v.mp4"),
    ]
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        side_effect=lambda p: p not in ["/movies/o1.mp4", "/movies/o2.mp4"],
    ):
        await cleaner.remove_orphan_movies(result)

    assert mocks["movie_writer"].delete.call_count == 2
    mocks["movie_writer"].delete.assert_any_call("m-1")
    mocks["movie_writer"].delete.assert_any_call("m-2")
    assert result.deleted == 2


@pytest.mark.asyncio
async def test_remove_orphan_movies_error_os_path_exists_propaga():
    """Error en os.path.exists: se propaga la excepción."""
    peliculas = [
        Movie(id="m-1", title="Error", path="/movies/error.mp4"),
        Movie(id="m-2", title="OK", path="/movies/ok.mp4"),
    ]
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
    )

    def exists_side_effect(p):
        if p == "/movies/error.mp4":
            raise OSError("Permission denied")
        return True

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            side_effect=exists_side_effect,
        ),
        pytest.raises(OSError, match="Permission denied"),
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_error_delete_propaga():
    """Error en writer.delete: se propaga."""
    pelicula = Movie(id="m-1", title="Fail", path="/movies/fail.mp4")
    cleaner, _mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        movie_writer=Mock(delete=Mock(side_effect=Exception("DB error"))),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            return_value=False,
        ),
        pytest.raises(Exception, match="DB error"),
    ):
        await cleaner.remove_orphan_movies(result)

    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_movies_id_none():
    """Película sin ID: delete llamado con None."""
    pelicula = Movie(id=None, title="NoID", path="/movies/noid.mp4")
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=False,
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with(None)
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_movies_path_vacio():
    """Película con path vacío: os.path.exists devuelve False -> se elimina."""
    pelicula = Movie(id="m-1", title="EmptyPath", path="")
    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=False,
    ):
        await cleaner.remove_orphan_movies(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_movies_log_info():
    """Logea INFO por cada película eliminada."""
    pelicula = Movie(id="m-1", title="Logged", path="/movies/logged.mp4")
    cleaner, _mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.logger"
        ) as mock_logger,
    ):
        await cleaner.remove_orphan_movies(result)

    mock_logger.info.assert_called_once()
    args = mock_logger.info.call_args[0]
    assert "Película huérfana eliminada" in args[0]
    assert "Logged" in args[1]


# =====================================================================
# SERIES
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_series_sin_series_no_llama_delete():
    """Catálogo vacío de series: no llama a delete."""
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=[])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=True,
    ):
        await cleaner.remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_todas_existen_no_elimina():
    """Series cuyos directorios existen: no elimina ninguna."""
    series = [
        Serie(id="s-1", name="Serie 1", path="/series/s1"),
        Serie(id="s-2", name="Serie 2", path="/series/s2"),
    ]
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=True,
    ):
        await cleaner.remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_una_huerfana_elimina():
    """Una serie sin directorio: se elimina e incrementa deleted."""
    series = [
        Serie(id="s-1", name="Orphan", path="/series/orphan"),
        Serie(id="s-2", name="Valid", path="/series/valid"),
    ]
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        side_effect=lambda p: p != "/series/orphan",
    ):
        await cleaner.remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_called_once_with("s-1")
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_series_multiples_huerfanas():
    """Múltiples series huérfanas: todas se eliminan."""
    series = [
        Serie(id="s-1", name="Orphan 1", path="/series/o1"),
        Serie(id="s-2", name="Orphan 2", path="/series/o2"),
        Serie(id="s-3", name="Valid", path="/series/v"),
    ]
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        side_effect=lambda p: p not in ["/series/o1", "/series/o2"],
    ):
        await cleaner.remove_orphan_series(result)

    assert mocks["serie_writer"].delete.call_count == 2
    mocks["serie_writer"].delete.assert_any_call("s-1")
    mocks["serie_writer"].delete.assert_any_call("s-2")
    assert result.deleted == 2


@pytest.mark.asyncio
async def test_remove_orphan_series_error_os_path_exists_propaga():
    """Error en os.path.exists para serie: se propaga la excepción."""
    series = [
        Serie(id="s-1", name="Error", path="/series/error"),
        Serie(id="s-2", name="OK", path="/series/ok"),
    ]
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    def exists_side_effect(p):
        if p == "/series/error":
            raise OSError("Permission denied")
        return True

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            side_effect=exists_side_effect,
        ),
        pytest.raises(OSError, match="Permission denied"),
    ):
        await cleaner.remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_not_called()
    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_error_delete_propaga():
    """Error en writer.delete para serie: se propaga."""
    serie = Serie(id="s-1", name="Fail", path="/series/fail")
    cleaner, _mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        serie_writer=Mock(delete=Mock(side_effect=Exception("DB error"))),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            return_value=False,
        ),
        pytest.raises(Exception, match="DB error"),
    ):
        await cleaner.remove_orphan_series(result)

    assert result.deleted == 0


@pytest.mark.asyncio
async def test_remove_orphan_series_id_none():
    """Serie sin ID: delete llamado con None."""
    serie = Serie(id=None, name="NoID", path="/series/noid")
    cleaner, mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        return_value=False,
    ):
        await cleaner.remove_orphan_series(result)

    mocks["serie_writer"].delete.assert_called_once_with(None)
    assert result.deleted == 1


@pytest.mark.asyncio
async def test_remove_orphan_series_log_info():
    """Logea INFO por cada serie eliminada."""
    serie = Serie(id="s-1", name="LoggedSerie", path="/series/logged")
    cleaner, _mocks = _make_cleaner(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
    )

    result = SyncResult()
    with (
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.services.catalog_orphan_cleaner.logger"
        ) as mock_logger,
    ):
        await cleaner.remove_orphan_series(result)

    mock_logger.info.assert_called_once()
    args = mock_logger.info.call_args[0]
    assert "Serie huérfana eliminada" in args[0]
    assert "LoggedSerie" in args[1]


# =====================================================================
# MIXTO
# =====================================================================


@pytest.mark.asyncio
async def test_remove_orphan_peliculas_y_series_independientes():
    """Limpieza de películas y series son independientes."""
    peliculas = [Movie(id="m-1", title="M1", path="/movies/m1.mp4")]
    series = [Serie(id="s-1", name="S1", path="/series/s1")]

    cleaner, mocks = _make_cleaner(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
        serie_reader=Mock(list_all=Mock(return_value=series)),
    )

    result = SyncResult()
    with patch(
        "src.catalog.application.services.catalog_orphan_cleaner.os.path.exists",
        side_effect=lambda p: False,
    ):
        await cleaner.remove_orphan_movies(result)
        await cleaner.remove_orphan_series(result)

    mocks["movie_writer"].delete.assert_called_once_with("m-1")
    mocks["serie_writer"].delete.assert_called_once_with("s-1")
    assert result.deleted == 2


# =====================================================================
# COMPATIBILIDAD / INYECCIÓN
# =====================================================================


@pytest.mark.asyncio
async def test_injected_cleaner_used_in_use_case():
    """Inyección opcional de CatalogOrphanCleaner respetada en use case."""
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    cleaner = Mock()
    cleaner.remove_orphan_movies = AsyncMock()
    cleaner.remove_orphan_series = AsyncMock()

    movie_reader = Mock()
    movie_reader.list_all.return_value = []
    movie_reader.search.return_value = []
    movie_writer = Mock()
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = []
    serie_writer = Mock()
    metadata = Mock()
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)

    uc = SyncCatalogUseCase(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=MediaFilenameParser(),
        movies_folder="/movies",
        series_folder="/series",
        catalog_orphan_cleaner=cleaner,
    )

    # Mocks para execute()
    uc._backfill_local_metadata = AsyncMock()
    uc._sync_single_movie = AsyncMock()
    uc._sync_single_serie = AsyncMock()
    uc._group_episode_files_by_serie = Mock(return_value={})
    uc._find_all_video_files = Mock(
        side_effect=[
            ["/movies/m.mp4"],
            ["/series/s/s01e01.mp4"],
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
        await uc.execute()

    cleaner.remove_orphan_movies.assert_called_once()
    cleaner.remove_orphan_series.assert_called_once()


@pytest.mark.asyncio
async def test_remove_orphan_movies_wrapper_instance_monkeypatch():
    """_remove_orphan_movies como wrapper permite monkeypatch en tests."""
    from src.catalog.application.use_cases.sync_catalog import (
        SyncCatalogUseCase,
        SyncResult,
    )
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    movie_reader = Mock()
    movie_reader.list_all.return_value = []
    movie_reader.search.return_value = []
    movie_writer = Mock()
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = []
    serie_writer = Mock()
    metadata = Mock()
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)

    uc = SyncCatalogUseCase(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=MediaFilenameParser(),
        movies_folder="/movies",
        series_folder="/series",
    )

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
async def test_remove_orphan_series_wrapper_instance_monkeypatch():
    """_remove_orphan_series como wrapper permite monkeypatch en tests."""
    from src.catalog.application.use_cases.sync_catalog import (
        SyncCatalogUseCase,
        SyncResult,
    )
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    movie_reader = Mock()
    movie_reader.list_all.return_value = []
    movie_reader.search.return_value = []
    movie_writer = Mock()
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = []
    serie_writer = Mock()
    metadata = Mock()
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)

    uc = SyncCatalogUseCase(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=MediaFilenameParser(),
        movies_folder="/movies",
        series_folder="/series",
    )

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
@patch.object(CatalogOrphanCleaner, "_can_delete", Mock(return_value=True))
async def test_remove_orphan_os_path_exists_module_patch():
    """os.path.exists del módulo sync_catalog sigue siendo parcheable (via wrapper)."""
    from src.catalog.application.use_cases.sync_catalog import (
        SyncCatalogUseCase,
        SyncResult,
    )
    from src.catalog.domain.models import Movie
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    movie_reader = Mock(
        list_all=Mock(
            return_value=[Movie(id="m-1", title="Test", path="/movies/test.mp4")]
        )
    )
    movie_writer = Mock()
    serie_reader = Mock(list_all=Mock(return_value=[]))
    serie_writer = Mock()
    metadata = Mock()
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)
    parser = Mock(spec=MediaFilenameParser)
    parser.parse_movie.return_value.title = "x"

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
    uc._find_all_video_files = Mock(return_value=["/movies/test.mp4"])

    result = SyncResult()
    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=False,
    ) as mock_exists:
        await uc._remove_orphan_movies(result)

    assert mock_exists.call_count == 1
    assert result.deleted == 1


# =====================================================================
# A-07: borrado seguro por carpeta de primer nivel
# =====================================================================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "contenido, ruta_huerfana, se_borra",
    [
        # La categoría está montada y tiene vídeos: el archivo se borró.
        (["action/otra.mkv"], "action/borrada.mkv", True),
        # Categoría presente pero vacía (punto de montaje sin montar).
        (["drama/otra.mkv", "action/"], "action/borrada.mkv", False),
        # Categoría ausente.
        (["drama/otra.mkv"], "action/borrada.mkv", False),
        # Ruta fuera de la raíz configurada: no se puede verificar.
        (["action/otra.mkv"], "../fuera/borrada.mkv", False),
    ],
)
async def test_solo_borra_peliculas_con_la_carpeta_montada(
    tmp_path, contenido, ruta_huerfana, se_borra
):
    raiz = tmp_path / "peliculas"
    for entrada in contenido:
        destino = raiz / entrada
        if entrada.endswith("/"):
            destino.mkdir(parents=True)
        else:
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(b"x")
    movie = Movie(id="m-1", title="X", path=str(raiz / ruta_huerfana))
    reader = Mock(list_all=Mock(return_value=[movie]))
    writer = Mock(spec=IMovieWriter)
    cleaner = CatalogOrphanCleaner(
        reader, writer, Mock(), Mock(), movies_folder=str(raiz)
    )

    await cleaner.remove_orphan_movies(SyncResult())

    assert writer.delete.called is se_borra


@pytest.mark.asyncio
async def test_no_borra_una_serie_cuya_carpeta_ha_desaparecido(tmp_path):
    (tmp_path / "Otra" / "S01").mkdir(parents=True)
    (tmp_path / "Otra" / "S01" / "e.mkv").write_bytes(b"x")
    serie = Serie(id="s-1", name="Ausente", path=str(tmp_path / "Ausente"))
    writer = Mock(spec=ISerieWriter)
    cleaner = CatalogOrphanCleaner(
        Mock(),
        Mock(),
        Mock(list_all=Mock(return_value=[serie])),
        writer,
        series_folder=str(tmp_path),
    )

    await cleaner.remove_orphan_series(SyncResult())

    writer.delete.assert_not_called()


@pytest.mark.asyncio
async def test_el_caso_de_uso_entrega_las_raices_a_la_limpieza(tmp_path):
    movie = Movie(id="m-1", title="X", path=str(tmp_path / "action" / "x.mkv"))
    writer = Mock(spec=IMovieWriter)
    use_case = SyncCatalogUseCase(
        movie_reader=Mock(list_all=Mock(return_value=[movie])),
        movie_writer=writer,
        serie_reader=Mock(),
        serie_writer=Mock(),
        metadata_provider=Mock(),
        poster_service=Mock(),
        filename_parser=Mock(),
        movies_folder=str(tmp_path),
    )

    await use_case._remove_orphan_movies(SyncResult())

    writer.delete.assert_not_called()
