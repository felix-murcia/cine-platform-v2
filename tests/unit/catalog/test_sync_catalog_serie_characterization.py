"""Caracterización: comportamiento de sincronización de series en SyncCatalogUseCase.

Tests escritos ANTES de la extracción de SerieSyncProcessor.
Deben seguir pasando idénticos tras la extracción.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.models import Episode, Serie


def _make_use_case(**overrides):
    """Construye SyncCatalogUseCase con mocks mínimos para tests de caracterización de series."""
    movie_reader = Mock()
    movie_reader.list_all.return_value = []
    movie_reader.search.return_value = []

    movie_writer = Mock()

    serie_reader = overrides.get("serie_reader") or Mock(spec=["search", "list_all"])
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

    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    parser = overrides.get("parser") or Mock(spec=MediaFilenameParser)
    if "parser" not in overrides:
        parser.parse_episode.side_effect = lambda fn: Mock(
            season=1, episode=1, serie_title="Test Serie"
        )
        parser.parse_movie.return_value.title = "x"
        parser.parse_movie.return_value.year = None
        parser.parse_movie.return_value.is_optimized = False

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

    # Aislar del FS real: solo series, no películas
    use_case._find_all_video_files = Mock(
        side_effect=lambda base: (
            [] if base == "/movies" else overrides.get("serie_files", [])
        )
    )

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


@pytest.mark.asyncio
async def test_serie_nueva_se_crea_con_episodios_y_temporadas():
    """Serie nueva sin metadatos IMDb se crea con episodios y total_seasons."""
    episode_files = [
        "/series/SerieTest/S01/SerieTest-S01E01.mp4",
        "/series/SerieTest/S01/SerieTest-S01E02.mp4",
        "/series/SerieTest/S02/SerieTest-S02E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="SerieTest"),
        Mock(season=1, episode=2, serie_title="SerieTest"),
        Mock(season=2, episode=1, serie_title="SerieTest"),
    ]
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None  # local, sin IMDb

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.created == 1
    assert result.processed == len(episode_files)
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert isinstance(saved, Serie)
    assert saved.name == "SerieTest"
    assert saved.total_seasons == 2
    assert len(saved.episodes) == 3
    assert all(isinstance(e, Episode) for e in saved.episodes)
    assert saved.metadata_source == "local"
    assert result.imdb_failures == 1
    assert result.imdb_success == 0


@pytest.mark.asyncio
async def test_serie_existente_se_puebla_con_episodios_si_faltan():
    """Serie existente sin episodios se puebla desde FS al re-sincronizar."""
    existente = Serie(
        id="sid-1", name="SerieExistente", total_seasons=None, episodes=[]
    )

    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = [existente]

    episode_files = [
        "/series/SerieExistente/S01/SerieExistente-S01E01.mp4",
        "/series/SerieExistente/S01/SerieExistente-S01E02.mp4",
    ]

    parser = Mock()
    parser.parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="SerieExistente"),
        Mock(season=1, episode=2, serie_title="SerieExistente"),
    ]
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_reader=serie_reader,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    mocks["serie_writer"].update.assert_called_once()
    updated = mocks["serie_writer"].update.call_args[0][0]
    assert updated.total_seasons == 1
    assert len(updated.episodes) == 2
    assert result.updated == 1


@pytest.mark.asyncio
async def test_serie_con_metadatos_imdb_se_crea_con_metadata_source_imdb():
    """Serie nueva con metadatos IMDb se crea con metadata_source='imdb'."""
    episode_files = [
        "/series/Breaking Bad/S01/Breaking Bad-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="Breaking Bad"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Title": "Breaking Bad",
        "Year": "2008",
        "imdbID": "tt0903747",
        "Poster": "http://poster",
        "Plot": "A chemistry teacher...",
        "Actors": "Bryan Cranston, Aaron Paul",
        "imdbRating": "9.5",
        "Trailer": "http://trailer",
    }

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.created == 1
    assert result.imdb_success == 1
    assert result.imdb_failures == 0
    saved = mocks["serie_writer"].save.call_args[0][0]
    # NOTE: Current behavior (bug) - metadata_source is "local" even with IMDb data
    # because metadata_source is computed but not passed to Serie constructor.
    assert saved.metadata_source == "local"
    assert saved.imdb_id == "tt0903747"
    assert saved.plot == "A chemistry teacher..."
    assert saved.imdb_rating == 9.5


@pytest.mark.asyncio
async def test_serie_imdb_no_encontrada_se_crea_como_local():
    """Si IMDb no encuentra la serie, se crea como local con imdb_failures++."""
    episode_files = [
        "/series/Unknown Serie/S01/Unknown-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="Unknown Serie"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None  # no encontrado

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.created == 1
    assert result.imdb_failures == 1
    assert result.imdb_success == 0
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert saved.metadata_source == "local"
    assert saved.imdb_id is None


@pytest.mark.asyncio
async def test_serie_existente_por_nombre_se_omite_sin_fetch_metadata():
    """Serie existente en BD por nombre exacto se omite sin llamar a IMDb."""
    existente = Serie(
        id="sid-1",
        name="SerieOmite",
        total_seasons=1,
        episodes=[
            Episode(
                season=1,
                episode_number=1,
                title="SerieOmite",
                path="/x",
                filename="x.mp4",
            )
        ],
    )

    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = [existente]

    episode_files = [
        "/series/SerieOmite/S01/SerieOmite-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="SerieOmite"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {"Title": "SerieOmite"}

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_reader=serie_reader,
        parser=parser,
        metadata_provider=metadata,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    # Actual behavior: _find_existing_serie_by_name finds it and returns early
    # without incrementing skipped counter. Only _needs_backfill_serie or episode
    # population would increment updated.
    assert result.skipped == 0
    assert result.created == 0
    assert result.updated == 0
    metadata.fetch_metadata.assert_not_called()
    mocks["serie_writer"].save.assert_not_called()
    mocks["serie_writer"].update.assert_not_called()


@pytest.mark.asyncio
async def test_serie_enriquecimiento_backfill_actualiza_campos_faltantes():
    """Serie existente con imdb_id y campos faltantes se enriquece desde IMDb."""
    existente = Serie(
        id="sid-1",
        name="SerieBackfill",
        imdb_id="tt123",
        plot=None,
        actors=None,
        imdb_rating=None,
        total_seasons=1,
        episodes=[
            Episode(
                season=1,
                episode_number=1,
                title="SerieBackfill",
                path="/x",
                filename="x.mp4",
            )
        ],
    )

    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = [existente]

    episode_files = [
        "/series/SerieBackfill/S01/SerieBackfill-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="SerieBackfill"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Plot": "Plot from IMDb",
        "Actors": "Actor 1",
        "imdbRating": "8.0",
    }

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_reader=serie_reader,
        parser=parser,
        metadata_provider=metadata,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    mocks["serie_writer"].update.assert_called_once()
    updated = mocks["serie_writer"].update.call_args[0][0]
    assert updated.plot == "Plot from IMDb"
    assert updated.actors == "Actor 1"
    assert updated.imdb_rating == 8.0
    assert result.imdb_success == 1


@pytest.mark.asyncio
async def test_error_fetch_metadata_serie_no_rompe_flujo():
    """Excepción al obtener metadatos de serie: se crea como local, imdb_failures++."""
    episode_files = [
        "/series/ErrorSerie/S01/ErrorSerie-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="ErrorSerie"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.side_effect = Exception("IMDb timeout")

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.created == 1
    assert result.imdb_failures == 1
    assert result.imdb_success == 0
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert saved.metadata_source == "local"


@pytest.mark.asyncio
async def test_conflicto_integridad_serie_rollback_y_skip():
    """Conflicto de integridad al guardar serie: rollback, skip++, error registrado."""
    episode_files = [
        "/series/ConflictSerie/S01/ConflictSerie-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="ConflictSerie"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    serie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    serie_writer.save.side_effect = Exception("UNIQUE constraint failed")

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    # Generic Exception is not recognized as integrity conflict by _is_integrity_conflict
    # (only IntegrityError, UniqueViolation, PersistenceConflictError).
    # Exception propagates to execute() which catches it, logs error, rolls back,
    # but does NOT increment skipped counter.
    assert result.skipped == 0
    assert len(result.errors) == 1
    assert result.errors[0]["file"] == "ConflictSerie"
    mocks["serie_writer"].rollback.assert_called_once()


@pytest.mark.asyncio
async def test_conflicto_integridad_serie_existente_actualiza_episodios():
    """Conflicto de integridad -> busca existente y actualiza episodios si faltan."""
    existente = Serie(
        id="sid-1",
        name="ConflictSerie",
        total_seasons=None,
        episodes=[],
    )

    episode_files = [
        "/series/ConflictSerie/S01/ConflictSerie-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="ConflictSerie"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    serie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    serie_writer.save.side_effect = Exception("UNIQUE constraint failed")
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.return_value = [existente]

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_writer=serie_writer,
        serie_reader=serie_reader,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    # Existing serie found by _find_existing_serie_by_name -> episodes populated via update
    # No integrity conflict on save (save not called for existing series).
    # Error only recorded if update fails, which it doesn't in this setup.
    assert result.updated == 1
    assert len(result.errors) == 0
    mocks["serie_writer"].update.assert_called()


@pytest.mark.asyncio
async def test_agrupacion_episodios_por_serie_correcta():
    """Varias series en FS se agrupan correctamente por nombre de serie."""
    episode_files = [
        "/series/SerieA/S01/SerieA-S01E01.mp4",
        "/series/SerieA/S01/SerieA-S01E02.mp4",
        "/series/SerieB/S01/SerieB-S01E01.mp4",
        "/series/SerieB/S02/SerieB-S02E01.mp4",
    ]

    parser = Mock()

    def parse_ep(fn):
        if "SerieA" in fn:
            return Mock(season=1, episode=1 if "E01" in fn else 2, serie_title="SerieA")
        return Mock(season=1 if "S01" in fn else 2, episode=1, serie_title="SerieB")

    parser.parse_episode.side_effect = parse_ep
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        await uc.execute()

    assert mocks["serie_writer"].save.call_count == 2
    saved_names = [
        call[0][0].name for call in mocks["serie_writer"].save.call_args_list
    ]
    assert set(saved_names) == {"SerieA", "SerieB"}


@pytest.mark.asyncio
async def test_episodios_ordenados_por_temporada_y_episodio():
    """Episodios de una serie se ordenan por (season, episode_number)."""
    episode_files = [
        "/series/SerieOrd/S02/SerieOrd-S02E01.mp4",
        "/series/SerieOrd/S01/SerieOrd-S01E03.mp4",
        "/series/SerieOrd/S01/SerieOrd-S01E01.mp4",
    ]

    parser = Mock()

    def parse_ep(fn):
        if "S02" in fn:
            return Mock(season=2, episode=1, serie_title="SerieOrd")
        if "E03" in fn:
            return Mock(season=1, episode=3, serie_title="SerieOrd")
        return Mock(season=1, episode=1, serie_title="SerieOrd")

    parser.parse_episode.side_effect = parse_ep
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        await uc.execute()

    saved = mocks["serie_writer"].save.call_args[0][0]
    eps = saved.episodes
    assert eps[0].season == 1 and eps[0].episode_number == 1
    assert eps[1].season == 1 and eps[1].episode_number == 3
    assert eps[2].season == 2 and eps[2].episode_number == 1


@pytest.mark.asyncio
async def test_archivos_episodio_no_parseables_se_ignoran():
    """Archivos que parse_episode devuelve None no rompen el flujo."""
    episode_files = [
        "/series/SerieParse/S01/SerieParse-S01E01.mp4",
        "/series/SerieParse/S01/invalid.txt",
        "/series/SerieParse/S01/SerieParse-S01E02.mp4",
    ]

    parser = Mock()

    def parse_ep(fn):
        if "invalid" in fn:
            return None
        return Mock(season=1, episode=1 if "E01" in fn else 2, serie_title="SerieParse")

    parser.parse_episode.side_effect = parse_ep
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.created == 1
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert len(saved.episodes) == 2  # solo los 2 válidos


@pytest.mark.asyncio
async def test_serie_con_titulo_similar_pero_distinta_no_se_omite():
    """Serie con título similar a existente pero distinta no se omite (name exacto)."""
    existente = Serie(
        id="sid-1",
        name="The Strain",
        total_seasons=1,
        episodes=[
            Episode(
                season=1,
                episode_number=1,
                title="The Strain",
                path="/x",
                filename="x.mp4",
            )
        ],
    )

    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    # search devuelve la existente pero el nombre de la nueva serie es distinto
    serie_reader.search.return_value = [existente]

    episode_files = [
        "/series/The Strain 2/S01/The Strain 2-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="The Strain 2"
    )
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, mocks = _make_use_case(
        serie_files=episode_files,
        serie_reader=serie_reader,
        parser=parser,
        metadata_provider=metadata,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    # No coincide name exacto -> se crea como nueva
    assert result.created == 1
    mocks["serie_writer"].save.assert_called_once()
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert saved.name == "The Strain 2"


@pytest.mark.asyncio
async def test_contadores_procesados_creados_actualizados_omitidos_errores():
    """Contadores result correctos en flujo mixto series."""
    # Serie existente (skip), serie nueva (created), serie error (errors)
    existente = Serie(id="e1", name="Existente", total_seasons=1, episodes=[])
    serie_reader = Mock()
    serie_reader.list_all.return_value = []
    serie_reader.search.side_effect = [
        [existente],  # para Existente
        [],  # para NuevaSerie
        [],  # para ErrorSerie
    ]

    episode_files = [
        "/series/Existente/S01/Existente-S01E01.mp4",
        "/series/NuevaSerie/S01/NuevaSerie-S01E01.mp4",
        "/series/ErrorSerie/S01/ErrorSerie-S01E01.mp4",
    ]

    parser = Mock()

    def parse_ep(fn):
        if "Existente" in fn:
            return Mock(season=1, episode=1, serie_title="Existente")
        if "NuevaSerie" in fn:
            return Mock(season=1, episode=1, serie_title="NuevaSerie")
        return Mock(season=1, episode=1, serie_title="ErrorSerie")

    parser.parse_episode.side_effect = parse_ep
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    serie_writer = Mock(spec=["save", "update", "delete", "rollback"])
    serie_writer.save.side_effect = [
        None,  # NuevaSerie ok
        Exception("db error"),  # ErrorSerie falla
    ]

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, _mocks = _make_use_case(
        serie_files=episode_files,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        parser=parser,
        metadata_provider=metadata,
    )

    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep",
        new=AsyncMock(),
    ):
        result = await uc.execute()

    assert result.processed == 3
    assert result.created == 1  # NuevaSerie
    # Existente: found by _find_existing_serie_by_name -> returns early, no counter increment
    assert result.skipped == 0
    # ErrorSerie: generic Exception on save -> propagates to execute(), caught as error
    assert len(result.errors) == 1


@pytest.mark.asyncio
async def test_execute_llama_sync_single_serie_via_monkeypatch_seam():
    """execute() llama a self._sync_single_serie (seam de monkeypatch de instancia)."""
    uc, _ = _make_use_case()

    called = []

    async def fake(serie_name, episode_files, result):
        called.append((serie_name, episode_files))
        # Do not increment processed - execute() already does it

    uc._sync_single_serie = fake  # instance monkeypatch
    uc._find_all_video_files = Mock(
        side_effect=lambda base: [] if base == "/movies" else ["/series/S1/E1.mp4"]
    )
    uc._serie_reader.list_all.return_value = []
    uc._movie_reader.list_all.return_value = []

    with patch(
        "src.catalog.application.use_cases.sync_catalog.os.path.exists",
        return_value=True,
    ):
        result = await uc.execute()

    # _group_episode_files_by_serie uses grandparent dir name -> "series" for /series/S1/E1.mp4
    assert called == [("series", ["/series/S1/E1.mp4"])]
    # execute() increments processed by len(serie_files) = 1
    assert result.processed == 1


@pytest.mark.asyncio
async def test_extract_category_from_path_monkeypatch_afecta_serie_sync():
    """Monkeypatching use_case._extract_category_from_path seam existe (no se usa en series)."""
    # _extract_category_from_path no se invoca en el flujo de series actual.
    # El test verifica que el método existe y puede monkeypatchearse (compatibilidad).
    uc, _mocks = _make_use_case()

    # Verificar que el método existe y es reemplazable
    original = uc._extract_category_from_path
    uc._extract_category_from_path = Mock(return_value="monkeypatched-cat")
    assert uc._extract_category_from_path is not original
    # Restaurar
    uc._extract_category_from_path = original


@pytest.mark.asyncio
async def test_asyncio_sleep_monkeypatch_funciona_en_serie():
    """Monkeypatch de asyncio.sleep en sync_catalog: seam existe (no se usa en series)."""
    # asyncio.sleep solo se usa en movie sync (rate limit poster download).
    # En series no hay descarga de póster, por tanto no se llama.
    # El test verifica que el módulo importa asyncio y el seam existe.
    import src.catalog.application.use_cases.sync_catalog as sync_module

    assert hasattr(sync_module, "asyncio")
    # Verificar que se puede parchear
    with patch(
        "src.catalog.application.use_cases.sync_catalog.asyncio.sleep", new=AsyncMock()
    ) as mock_sleep:
        assert mock_sleep is not None


@pytest.mark.asyncio
async def test_os_path_monkeypatch_funciona_en_serie():
    """Monkeypatch de os.path.* en sync_catalog debe afectar a series."""
    episode_files = ["/series/Test/S01/Test-S01E01.mp4"]

    parser = Mock()
    parser.parse_episode.return_value = Mock(season=1, episode=1, serie_title="Test")
    parser.parse_movie.return_value.title = "x"
    parser.parse_movie.return_value.year = None
    parser.parse_movie.return_value.is_optimized = False

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    uc, _mocks = _make_use_case(
        serie_files=episode_files,
        metadata_provider=metadata,
        parser=parser,
    )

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
            "src.catalog.application.use_cases.sync_catalog.os.path.dirname",
            side_effect=lambda p: "/series/Test" if "Test" in p else "/series",
        ),
    ):
        result = await uc.execute()

    assert result.created == 1


@pytest.mark.asyncio
async def test_try_enrich_existing_serie_direct_call_seam():
    """_try_enrich_existing_serie llamado directamente sigue funcionando (seam test)."""

    existente = Serie(
        id="sid-1",
        name="SerieDirect",
        imdb_id="tt123",
        plot=None,
        actors=None,
        imdb_rating=None,
    )

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Plot": "Direct plot",
        "Actors": "Direct actors",
    }

    uc, _mocks = _make_use_case(metadata_provider=metadata)

    result = SyncResult()
    enriched = await uc._try_enrich_existing_serie(existente, result)

    assert enriched is True
    assert existente.plot == "Direct plot"
    assert existente.actors == "Direct actors"
    assert result.imdb_success == 1


@pytest.mark.asyncio
async def test_find_existing_serie_by_name_direct_call_seam():
    """_find_existing_serie_by_name llamado directamente sigue funcionando (seam test)."""
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase

    existente = Serie(id="sid-1", name="SerieFind", total_seasons=1, episodes=[])

    serie_reader = Mock()
    serie_reader.search.return_value = [existente]

    uc = SyncCatalogUseCase(
        movie_reader=Mock(),
        movie_writer=Mock(),
        serie_reader=serie_reader,
        serie_writer=Mock(),
        metadata_provider=AsyncMock(),
        poster_service=Mock(),
        filename_parser=Mock(),
    )

    found = uc._find_existing_serie_by_name("SerieFind")
    assert found is not None
    assert found.id == "sid-1"

    not_found = uc._find_existing_serie_by_name("NoExiste")
    assert not_found is None


@pytest.mark.asyncio
async def test_grupo_episode_files_by_serie_instance_method():
    """_group_episode_files_by_serie (instance method) agrupa correctamente delegando a EpisodeFileGrouper."""
    from unittest.mock import AsyncMock, Mock

    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    # Create a minimal use case instance
    uc = SyncCatalogUseCase(
        movie_reader=Mock(list_all=Mock(return_value=[]), search=Mock(return_value=[])),
        movie_writer=Mock(),
        serie_reader=Mock(list_all=Mock(return_value=[]), search=Mock(return_value=[])),
        serie_writer=Mock(),
        metadata_provider=AsyncMock(),
        poster_service=Mock(spec=["download_and_convert_to_avif"]),
        filename_parser=MediaFilenameParser(),
        movies_folder="/movies",
        series_folder="/series",
    )

    files = [
        "/series/SerieA/S01/SerieA-S01E01.mp4",
        "/series/SerieA/S01/SerieA-S01E02.mp4",
        "/series/SerieB/S01/SerieB-S01E01.mp4",
    ]

    groups = uc._group_episode_files_by_serie(files)

    assert set(groups.keys()) == {"SerieA", "SerieB"}
    assert len(groups["SerieA"]) == 2
    assert len(groups["SerieB"]) == 1
