"""Unit tests for LocalMetadataBackfillProcessor collaborator."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.local_metadata_backfill_processor import (
    LocalMetadataBackfillProcessor,
)
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)


def _make_processor(**overrides):
    movie_reader = overrides.get("movie_reader") or Mock(spec=IMovieReader)
    if "movie_reader" not in overrides:
        movie_reader.list_all.return_value = []

    movie_writer = overrides.get("movie_writer") or Mock(spec=IMovieWriter)

    serie_reader = overrides.get("serie_reader") or Mock(spec=ISerieReader)
    if "serie_reader" not in overrides:
        serie_reader.list_all.return_value = []

    serie_writer = overrides.get("serie_writer") or Mock(spec=ISerieWriter)

    metadata = overrides.get("metadata_provider") or AsyncMock()

    processor = LocalMetadataBackfillProcessor(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
    )
    return processor, {
        "movie_reader": movie_reader,
        "movie_writer": movie_writer,
        "serie_reader": serie_reader,
        "serie_writer": serie_writer,
        "metadata": metadata,
    }


# =====================================================================
# PELÍCULAS
# =====================================================================


@pytest.mark.asyncio
async def test_backfill_pelicula_local_sin_imdb_id_actualiza():
    """Película local sin imdb_id: se busca por título/año y actualiza a 'imdb'."""
    pelicula = Movie(
        id="m-1",
        title="Test Movie",
        year=2024,
        path="/m/test.mp4",
        filename="test.mp4",
        imdb_id=None,
        plot=None,
        genre=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test Movie",
        "Year": "2024",
        "imdbID": "tt1234567",
        "Plot": "Test plot",
        "Genre": "Action",
        "Director": "Dir",
        "Actors": "Actors",
        "imdbRating": "8.5",
    }

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=METADATA)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert pelicula.metadata_source == "imdb"
    # imdb_id NO se actualiza en backfill (solo en sync inicial)
    assert pelicula.imdb_id is None
    assert pelicula.plot == "Test plot"
    assert pelicula.genre == "Action"
    mocks["movie_writer"].update.assert_called_with(pelicula)
    assert result.imdb_success == 1
    assert result.imdb_failures == 0


@pytest.mark.asyncio
async def test_backfill_pelicula_con_imdb_id_tambien_busca_por_titulo():
    """Película local con imdb_id: se busca por título/año (no por imdb_id)."""
    pelicula = Movie(
        id="m-1",
        title="Test Movie",
        year=2024,
        path="/m/test.mp4",
        filename="test.mp4",
        imdb_id="tt9999999",
        plot=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test Movie",
        "Year": "2024",
        "imdbID": "tt1234567",
        "Plot": "Test plot",
    }

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=METADATA)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        await processor.backfill_local_metadata(SyncResult())

    kwargs = mocks["metadata"].fetch_metadata.call_args.kwargs
    assert kwargs["title"] == "Test Movie"
    assert kwargs["year"] == 2024
    assert kwargs.get("imdb_id") is None
    assert pelicula.metadata_source == "imdb"


@pytest.mark.asyncio
async def test_backfill_pelicula_sin_resultados_mantiene_local():
    """IMDb devuelve None -> metadata_source sigue 'local', no incrementa imdb_failures."""
    pelicula = Movie(
        id="m-1",
        title="Unknown",
        year=2024,
        path="/m/u.mp4",
        filename="u.mp4",
        imdb_id="tt999",
        metadata_source="local",
    )

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=None)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert pelicula.metadata_source == "local"
    mocks["movie_writer"].update.assert_not_called()
    assert result.imdb_failures == 0


@pytest.mark.asyncio
async def test_backfill_pelicula_error_api_incrementa_failures_y_continua():
    """Excepción en fetch_metadata -> imdb_failures++, continúa con siguiente."""
    pelicula_error = Movie(
        id="m-1",
        title="Error",
        year=2024,
        path="/m/e.mp4",
        filename="e.mp4",
        metadata_source="local",
    )
    pelicula_ok = Movie(
        id="m-2",
        title="OK",
        year=2023,
        path="/m/o.mp4",
        filename="o.mp4",
        metadata_source="local",
    )

    def fetch_side_effect(title, year, media_type):
        if title == "Error":
            raise RuntimeError("IMDb timeout")
        return {"Title": title, "Year": str(year), "imdbID": f"tt{year}", "Plot": "OK"}

    processor, _mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula_error, pelicula_ok])),
        metadata_provider=Mock(fetch_metadata=AsyncMock(side_effect=fetch_side_effect)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert pelicula_error.metadata_source == "local"
    assert pelicula_ok.metadata_source == "imdb"
    assert result.imdb_failures == 1
    assert result.imdb_success == 1


@pytest.mark.asyncio
async def test_backfill_pelicula_ya_imdb_se_omite():
    """Película con metadata_source='imdb' no se procesa."""
    pelicula = Movie(
        id="m-1",
        title="IMDb",
        year=2024,
        path="/m/i.mp4",
        filename="i.mp4",
        metadata_source="imdb",
    )

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula]))
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    mocks["metadata"].fetch_metadata.assert_not_called()
    mocks["movie_writer"].update.assert_not_called()
    assert result.imdb_success == 0


@pytest.mark.asyncio
async def test_backfill_pelicula_campos_llenos_no_sobrescritos():
    """Campos ya con valor no se sobrescriben."""
    pelicula = Movie(
        id="m-1",
        title="Test",
        year=2024,
        path="/m/t.mp4",
        filename="t.mp4",
        plot="Existing plot",
        genre=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test",
        "Year": "2024",
        "imdbID": "tt1",
        "Plot": "IMDb plot",
        "Genre": "Action",
    }

    processor, _mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=METADATA)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        await processor.backfill_local_metadata(SyncResult())

    assert pelicula.plot == "Existing plot"  # preservado
    assert pelicula.genre == "Action"  # llenado


@pytest.mark.asyncio
async def test_backfill_peliculas_multiples_rate_limiting():
    """Múltiples películas: rate limiting (asyncio.sleep) llamado después de cada una."""
    peliculas = [
        Movie(
            id="m-1",
            title="M1",
            year=2020,
            path="/m/1.mp4",
            filename="1.mp4",
            metadata_source="local",
        ),
        Movie(
            id="m-2",
            title="M2",
            year=2021,
            path="/m/2.mp4",
            filename="2.mp4",
            metadata_source="local",
        ),
    ]

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=peliculas)),
        metadata_provider=AsyncMock(
            fetch_metadata=AsyncMock(
                return_value={
                    "Title": "X",
                    "Year": "2020",
                    "imdbID": "tt1",
                    "Plot": "P",
                }
            )
        ),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ) as mock_sleep:
        await processor.backfill_local_metadata(SyncResult())

    assert all(p.metadata_source == "imdb" for p in peliculas)
    assert mocks["movie_writer"].update.call_count == 2
    assert mock_sleep.await_count == 2


# =====================================================================
# SERIES
# =====================================================================


@pytest.mark.asyncio
async def test_backfill_serie_local_actualiza():
    """Serie local: se busca por título/año y actualiza a 'imdb'."""
    serie = Serie(
        id="s-1",
        name="Test Serie",
        year_start=2020,
        path="/s/test",
        imdb_id=None,
        plot=None,
        genre=None,
        metadata_source="local",
    )

    METADATA = {
        "Title": "Test Serie",
        "Year": "2020",
        "imdbID": "tt7777777",
        "Plot": "Serie plot",
        "Genre": "Drama",
        "Director": "Creator",
        "Actors": "Actors",
        "imdbRating": "9.0",
    }

    processor, mocks = _make_processor(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=METADATA)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert serie.metadata_source == "imdb"
    assert serie.imdb_id is None  # no actualizado en backfill
    assert serie.plot == "Serie plot"
    assert serie.genre == "Drama"
    assert serie.creator == "Creator"
    mocks["serie_writer"].update.assert_called_with(serie)
    assert result.imdb_success == 1


@pytest.mark.asyncio
async def test_backfill_serie_sin_resultados_mantiene_local():
    """IMDb devuelve None para serie -> metadata_source sigue 'local'."""
    serie = Serie(
        id="s-1",
        name="Unknown",
        year_start=2020,
        path="/s/u",
        imdb_id="tt999",
        metadata_source="local",
    )

    processor, mocks = _make_processor(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        metadata_provider=AsyncMock(fetch_metadata=AsyncMock(return_value=None)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert serie.metadata_source == "local"
    mocks["serie_writer"].update.assert_not_called()
    assert result.imdb_failures == 0


@pytest.mark.asyncio
async def test_backfill_serie_error_api_incrementa_failures():
    """Excepción en fetch_metadata para serie -> imdb_failures++."""
    serie = Serie(
        id="s-1", name="Error", year_start=2020, path="/s/e", metadata_source="local"
    )

    processor, _mocks = _make_processor(
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        metadata_provider=AsyncMock(
            fetch_metadata=AsyncMock(side_effect=Exception("timeout"))
        ),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert serie.metadata_source == "local"
    assert result.imdb_failures == 1


@pytest.mark.asyncio
async def test_backfill_serie_ya_imdb_se_omite():
    """Serie con metadata_source='imdb' no se procesa."""
    serie = Serie(
        id="s-1", name="IMDb", year_start=2020, path="/s/i", metadata_source="imdb"
    )

    processor, mocks = _make_processor(
        serie_reader=Mock(list_all=Mock(return_value=[serie]))
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    mocks["metadata"].fetch_metadata.assert_not_called()
    assert result.imdb_success == 0


@pytest.mark.asyncio
async def test_backfill_serie_getattr_metadata_source_default():
    """Serie sin metadata_source usa default 'local' via getattr."""
    # Usamos un objeto Serie real pero eliminamos el atributo después
    legacy = Serie(
        id="s-1",
        name="Legacy",
        year_start=2020,
        path="/s/legacy",
        imdb_id=None,
        plot=None,
        metadata_source="local",
    )
    # Simular legacy sin metadata_source borrándolo
    delattr(legacy, "metadata_source")
    # El código usa getattr(serie, "metadata_source", "local") -> "local"

    processor, _mocks = _make_processor(
        serie_reader=Mock(list_all=Mock(return_value=[legacy])),
        metadata_provider=AsyncMock(
            fetch_metadata=AsyncMock(
                return_value={
                    "Title": "Legacy",
                    "Year": "2020",
                    "imdbID": "tt1",
                    "Plot": "P",
                }
            )
        ),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    # legacy fue procesado (getattr devuelve "local")
    assert result.imdb_success == 1


# =====================================================================
# MIXTO
# =====================================================================


@pytest.mark.asyncio
async def test_backfill_peliculas_y_series_mezcladas():
    """Backfill procesa tanto películas como series."""
    pelicula = Movie(
        id="m-1",
        title="Movie",
        year=2020,
        path="/m/m.mp4",
        filename="m.mp4",
        metadata_source="local",
    )
    serie = Serie(
        id="s-1",
        name="Serie",
        year_start=2020,
        path="/s/serie",
        metadata_source="local",
    )

    def fetch_metadata(title, year, media_type):
        if media_type == "movie":
            return {
                "Title": title,
                "Year": str(year),
                "imdbID": "tt1",
                "Plot": "Movie plot",
            }
        return {
            "Title": title,
            "Year": str(year),
            "imdbID": "tt2",
            "Plot": "Serie plot",
        }

    processor, _mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula])),
        serie_reader=Mock(list_all=Mock(return_value=[serie])),
        metadata_provider=Mock(fetch_metadata=AsyncMock(side_effect=fetch_metadata)),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    assert pelicula.metadata_source == "imdb"
    assert serie.metadata_source == "imdb"
    assert result.imdb_success == 2


@pytest.mark.asyncio
async def test_backfill_listas_vacias_no_llama_imdb():
    """Sin películas ni series -> no llama fetch_metadata."""
    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[])),
        serie_reader=Mock(list_all=Mock(return_value=[])),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = SyncResult()
        await processor.backfill_local_metadata(result)

    mocks["metadata"].fetch_metadata.assert_not_called()
    assert result.imdb_success == 0


@pytest.mark.asyncio
async def test_backfill_metadata_source_case_sensitive():
    """Solo 'local' exacto califica; 'LOCAL' no."""
    pelicula_lower = Movie(
        id="m-1",
        title="Lower",
        year=2020,
        path="/m/l.mp4",
        filename="l.mp4",
        metadata_source="local",
    )
    pelicula_upper = Movie(
        id="m-2",
        title="Upper",
        year=2020,
        path="/m/u.mp4",
        filename="u.mp4",
        metadata_source="LOCAL",
    )

    processor, mocks = _make_processor(
        movie_reader=Mock(list_all=Mock(return_value=[pelicula_lower, pelicula_upper])),
        metadata_provider=AsyncMock(
            fetch_metadata=AsyncMock(
                return_value={
                    "Title": "X",
                    "Year": "2020",
                    "imdbID": "tt1",
                    "Plot": "P",
                }
            )
        ),
    )

    with patch(
        "src.catalog.application.services.local_metadata_backfill_processor.asyncio.sleep",
        new=AsyncMock(),
    ):
        await processor.backfill_local_metadata(SyncResult())

    assert pelicula_lower.metadata_source == "imdb"
    assert pelicula_upper.metadata_source == "LOCAL"  # no cambió
    assert mocks["movie_writer"].update.call_count == 1


# =====================================================================
# COMPATIBILIDAD / INYECCIÓN
# =====================================================================


@pytest.mark.asyncio
async def test_injected_processor_used_in_use_case():
    """Inyección opcional de LocalMetadataBackfillProcessor respetada en use case."""
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    processor = Mock()
    processor.backfill_local_metadata = AsyncMock()

    movie_reader = Mock()
    movie_reader.list_all.return_value = []
    movie_reader.search.return_value = []
    movie_writer = Mock()
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = []
    serie_writer = Mock()
    metadata = AsyncMock()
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
        local_metadata_backfill_processor=processor,
    )

    uc._find_all_video_files = Mock(return_value=[])

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
    ):
        await uc.execute()

    # execute() crea su propio SyncResult, verificar que se llamó una vez
    processor.backfill_local_metadata.assert_awaited_once()
    called_result = processor.backfill_local_metadata.await_args[0][0]
    assert isinstance(called_result, SyncResult)


@pytest.mark.asyncio
async def test_backfill_wrapper_instance_monkeypatch_seam():
    """_backfill_local_metadata como wrapper permite monkeypatch en tests."""
    from src.catalog.application.use_cases.sync_catalog import (
        SyncCatalogUseCase,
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
    metadata = AsyncMock()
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

    async def fake_backfill(result):
        called.append(result)

    uc._backfill_local_metadata = fake_backfill  # instance monkeypatch
    uc._find_all_video_files = Mock(return_value=[])

    with (
        patch(
            "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
            new=AsyncMock(),
        ),
        patch("os.path.exists", return_value=True),
    ):
        result = await uc.execute()

    assert len(called) == 1
    assert called[0] is result
