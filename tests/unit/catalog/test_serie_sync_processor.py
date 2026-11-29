"""Unit tests for SerieSyncProcessor collaborator."""

from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch

import pytest
from src.catalog.application.services.serie_sync_processor import (
    SerieSyncProcessor,
)
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Episode, PosterImage, Serie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from tests.support.catalog_readers import cargar, lector_peliculas, lector_series
from src.shared.adapters.local_file_system import LocalFileSystem


def _make_processor(**overrides):
    serie_reader = overrides.get("serie_reader") or lector_series()
    if "serie_reader" not in overrides:
        cargar(serie_reader, [])
        cargar(serie_reader, [])

    serie_writer = overrides.get("serie_writer") or Mock(
        spec=["save", "update", "delete", "rollback", "save_poster"]
    )

    metadata = overrides.get("metadata_provider") or AsyncMock()

    processor = SerieSyncProcessor(
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        filename_parser=overrides.get("parser") or MediaFilenameParser(),
        extract_category_from_path=overrides.get(
            "extract_category_from_path", lambda p: "series"
        ),
        is_integrity_conflict=overrides.get("is_integrity_conflict", lambda e: False),
        safe_rollback=overrides.get("safe_rollback", lambda: None),
        files=LocalFileSystem(),
        poster_service=overrides.get("poster_service") or AsyncMock(),
    )
    return processor, {
        "serie_reader": serie_reader,
        "serie_writer": serie_writer,
        "metadata": metadata,
    }


@pytest.mark.asyncio
async def test_sync_single_serie_creates_new_serie_with_episodes():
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

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None  # local, sin IMDb

    processor, mocks = _make_processor(parser=parser, metadata_provider=metadata)

    with (
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.dirname",
            side_effect=lambda p: (
                "/series/SerieTest/S01"
                if "S01" in p
                else "/series/SerieTest/S02"
                if "S02" in p
                else "/series/SerieTest"
            ),
        ),
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.basename",
            side_effect=lambda p: p.split("/")[-1],
        ),
    ):
        result = SyncResult()
        await processor.sync_single_serie("SerieTest", episode_files, result)

    assert result.created == 1
    assert result.imdb_failures == 1
    assert result.imdb_success == 0
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert isinstance(saved, Serie)
    assert saved.name == "SerieTest"
    assert saved.total_seasons == 2
    assert len(saved.episodes) == 3
    assert all(isinstance(e, Episode) for e in saved.episodes)


@pytest.mark.asyncio
async def test_sync_single_serie_existing_puebla_episodios():
    """Serie existente sin episodios se puebla desde FS."""
    existente = Serie(
        id="sid-1", name="SerieExistente", total_seasons=None, episodes=[]
    )

    serie_reader = lector_series()
    cargar(serie_reader, [])
    cargar(serie_reader, [existente])

    episode_files = [
        "/series/SerieExistente/S01/SerieExistente-S01E01.mp4",
        "/series/SerieExistente/S01/SerieExistente-S01E02.mp4",
    ]

    parser = Mock()
    parser.parse_episode.side_effect = [
        Mock(season=1, episode=1, serie_title="SerieExistente"),
        Mock(season=1, episode=2, serie_title="SerieExistente"),
    ]

    processor, mocks = _make_processor(serie_reader=serie_reader, parser=parser)

    with (
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.dirname",
            side_effect=lambda p: "/series/SerieExistente/S01",
        ),
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.basename",
            side_effect=lambda p: p.split("/")[-1],
        ),
    ):
        result = SyncResult()
        await processor.sync_single_serie("SerieExistente", episode_files, result)

    mocks["serie_writer"].update.assert_called_once()
    updated = mocks["serie_writer"].update.call_args[0][0]
    assert updated.total_seasons == 1
    assert len(updated.episodes) == 2
    assert result.updated == 1


@pytest.mark.asyncio
async def test_sync_single_serie_skip_existing_with_episodes():
    """Serie existente con episodios se omite sin cambios."""
    existente = Serie(
        id="sid-1",
        name="SerieCompleta",
        total_seasons=1,
        episodes=[
            Episode(
                season=1,
                episode_number=1,
                title="SerieCompleta",
                path="/series/SerieCompleta/S01/SerieCompleta-S01E01.mp4",
                filename="SerieCompleta-S01E01.mp4",
            )
        ],
    )

    serie_reader = lector_series()
    cargar(serie_reader, [])
    cargar(serie_reader, [existente])

    episode_files = [
        "/series/SerieCompleta/S01/SerieCompleta-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="SerieCompleta"
    )

    processor, mocks = _make_processor(serie_reader=serie_reader, parser=parser)

    result = SyncResult()
    await processor.sync_single_serie("SerieCompleta", episode_files, result)

    mocks["serie_writer"].save.assert_not_called()
    mocks["serie_writer"].update.assert_not_called()
    assert result.created == 0
    assert result.updated == 0
    assert result.skipped == 0  # _find_existing_serie_by_name retorna temprano


@pytest.mark.asyncio
async def test_sync_single_serie_imdb_metadata():
    """Serie nueva con metadatos IMDb se crea con datos de IMDb."""
    episode_files = [
        "/series/Breaking Bad/S01/Breaking Bad-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="Breaking Bad"
    )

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

    processor, mocks = _make_processor(parser=parser, metadata_provider=metadata)

    with (
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.dirname",
            side_effect=lambda p: "/series/Breaking Bad",
        ),
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.basename",
            side_effect=lambda p: p.split("/")[-1],
        ),
    ):
        result = SyncResult()
        await processor.sync_single_serie("Breaking Bad", episode_files, result)

    assert result.created == 1
    assert result.imdb_success == 1
    assert result.imdb_failures == 0
    saved = mocks["serie_writer"].save.call_args[0][0]
    assert saved.imdb_id == "tt0903747"
    assert saved.plot == "A chemistry teacher..."
    assert saved.imdb_rating == 9.5


@pytest.mark.asyncio
async def test_try_enrich_existing_serie_updates_on_backfill():
    """Serie existente con imdb_id y campos faltantes se enriquece."""
    serie = Serie(
        id="sid-1",
        name="SerieBackfill",
        imdb_id="tt123",
        plot=None,
        actors=None,
        imdb_rating=None,
    )

    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Plot": "Plot from IMDb",
        "Actors": "Actor 1",
        "imdbRating": "8.0",
    }

    processor, mocks = _make_processor(metadata_provider=metadata)

    result = SyncResult()
    enriched = await processor.try_enrich_existing_serie(serie, result)

    assert enriched is True
    assert result.imdb_success == 1
    mocks["serie_writer"].update.assert_called_once_with(serie)
    assert serie.plot == "Plot from IMDb"
    assert serie.actors == "Actor 1"
    assert serie.imdb_rating == 8.0


@pytest.mark.asyncio
async def test_find_existing_serie_by_name():
    """Busca serie existente por nombre exacto."""
    existente = Serie(id="sid-1", name="SerieFind", total_seasons=1, episodes=[])

    serie_reader = lector_series()
    cargar(serie_reader, [existente])

    processor, _ = _make_processor(serie_reader=serie_reader)

    found = processor.find_existing_serie_by_name("SerieFind")
    assert found is not None
    assert found.id == "sid-1"

    not_found = processor.find_existing_serie_by_name("NoExiste")
    assert not_found is None


@pytest.mark.asyncio
async def test_discover_episodes_ordena_y_filtra():
    """Episodios se ordenan por (season, episode) y archivos no parseables se ignoran."""
    episode_files = [
        "/series/SerieOrd/S02/SerieOrd-S02E01.mp4",
        "/series/SerieOrd/S01/SerieOrd-S01E03.mp4",
        "/series/SerieOrd/S01/SerieOrd-S01E01.mp4",
        "/series/SerieOrd/S01/invalid.txt",
    ]

    parser = Mock()

    def parse_ep(fn):
        if "invalid" in fn:
            return None
        if "S02" in fn:
            return Mock(season=2, episode=1, serie_title="SerieOrd")
        if "E03" in fn:
            return Mock(season=1, episode=3, serie_title="SerieOrd")
        return Mock(season=1, episode=1, serie_title="SerieOrd")

    parser.parse_episode.side_effect = parse_ep

    processor, _ = _make_processor(parser=parser)

    episodes = processor.discover_episodes(episode_files)

    assert len(episodes) == 3
    assert episodes[0].season == 1 and episodes[0].episode_number == 1
    assert episodes[1].season == 1 and episodes[1].episode_number == 3
    assert episodes[2].season == 2 and episodes[2].episode_number == 1


@pytest.mark.asyncio
async def test_group_episode_files_by_serie_static():
    """Agrupación estática por nombre de serie (carpeta abuelo)."""
    files = [
        "/series/SerieA/S01/SerieA-S01E01.mp4",
        "/series/SerieA/S01/SerieA-S01E02.mp4",
        "/series/SerieB/S01/SerieB-S01E01.mp4",
    ]

    groups = SerieSyncProcessor.group_episode_files_by_serie(files)

    assert set(groups.keys()) == {"SerieA", "SerieB"}
    assert len(groups["SerieA"]) == 2
    assert len(groups["SerieB"]) == 1


@pytest.mark.asyncio
async def test_conflicto_integridad_rollback_y_skip():
    """Conflicto de integridad al guardar serie: rollback, skip++, error."""
    episode_files = [
        "/series/ConflictSerie/S01/ConflictSerie-S01E01.mp4",
    ]

    parser = Mock()
    parser.parse_episode.return_value = Mock(
        season=1, episode=1, serie_title="ConflictSerie"
    )

    serie_writer = Mock(spec=["save", "update", "delete", "rollback", "save_poster"])

    # Use exception with class name that _is_integrity_conflict recognizes
    class IntegrityError(Exception):
        pass

    serie_writer.save.side_effect = IntegrityError("UNIQUE constraint failed")

    rollback_mock = Mock()
    processor, _ = _make_processor(
        serie_writer=serie_writer,
        parser=parser,
        is_integrity_conflict=lambda e: (
            e.__class__.__name__
            in {"IntegrityError", "UniqueViolation", "PersistenceConflictError"}
        ),
        safe_rollback=rollback_mock,
    )
    processor._metadata.fetch_metadata = AsyncMock(return_value=None)

    with (
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.dirname",
            side_effect=lambda p: "/series/ConflictSerie",
        ),
        patch(
            "src.catalog.application.services.serie_sync_processor.os.path.basename",
            side_effect=lambda p: p.split("/")[-1],
        ),
    ):
        result = SyncResult()
        await processor.sync_single_serie("ConflictSerie", episode_files, result)

    assert result.skipped == 1
    assert len(result.errors) == 1
    rollback_mock.assert_called_once_with()


@pytest.mark.asyncio
async def test_injected_processor_is_used():
    """Inyección opcional de SerieSyncProcessor es respetada."""
    processor = Mock()
    processor.sync_single_serie = AsyncMock()
    processor.try_enrich_existing_serie = AsyncMock(return_value=False)
    processor.find_existing_serie_by_name = Mock(return_value=None)
    processor.discover_episodes = Mock(return_value=[])

    # Create a real use case with injected processor
    from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
    from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

    movie_reader = lector_peliculas()
    cargar(movie_reader, [])
    cargar(movie_reader, [])

    movie_writer = Mock()
    serie_reader = lector_series()
    cargar(serie_reader, [])
    cargar(serie_reader, [])
    serie_writer = Mock()

    metadata = AsyncMock()
    poster = Mock(spec=["download_and_convert_to_avif"])
    poster.download_and_convert_to_avif = AsyncMock(return_value=None)

    uc = SyncCatalogUseCase(
        unit_of_work=Mock(),
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=MediaFilenameParser(),
        movies_folder="/movies",
        series_folder="/series",
        serie_sync_processor=processor, files=LocalFileSystem())

    result = SyncResult()
    await uc._sync_single_serie(
        "TestSerie", ["/series/Test/S01/Test-S01E01.mp4"], result
    )
    processor.sync_single_serie.assert_awaited_once_with(
        "TestSerie", ["/series/Test/S01/Test-S01E01.mp4"], result
    )


@pytest.mark.asyncio
async def test_sync_single_serie_anade_los_episodios_nuevos():
    """Una serie con episodios incorpora los que aparecen después."""
    registrado = Episode(
        id="ep-1",
        season=1,
        episode_number=1,
        title="Título guardado",
        path="/series/Dark/S01/Dark-S01E01.mp4",
        filename="Dark-S01E01.mp4",
    )
    existente = Serie(id="sid-1", name="Dark", total_seasons=1, episodes=[registrado])
    serie_reader = lector_series()
    cargar(serie_reader, [existente])
    processor, mocks = _make_processor(serie_reader=serie_reader)
    result = SyncResult()

    await processor.sync_single_serie(
        "Dark",
        ["/series/Dark/S01/Dark-S01E01.mp4", "/series/Dark/S02/Dark-S02E01.mp4"],
        result,
    )

    mocks["serie_writer"].update.assert_called_once_with(existente)
    assert existente.episodes[0] is registrado
    assert [(e.season, e.episode_number) for e in existente.episodes] == [
        (1, 1),
        (2, 1),
    ]
    assert existente.total_seasons == 2
    assert result.updated == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("descarga", "guardados"), [(b"avif", 1), (None, 0), (OSError("x"), 0)]
)
async def test_la_serie_nueva_guarda_su_poster_en_la_bd(descarga, guardados):
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Poster": "https://externo.example/p.jpg",
        "imdbID": "tt1",
        "Plot": "p",
        "Actors": "a",
    }
    poster_service = AsyncMock()
    poster_service.download_and_convert_to_avif.side_effect = [descarga]
    writer = Mock(spec=["save", "update", "delete", "rollback", "save_poster"])
    writer.save.return_value = Serie(id="id-1", name="S")
    processor, _ = _make_processor(
        metadata_provider=metadata,
        poster_service=poster_service,
        serie_writer=writer,
    )
    result = SyncResult()

    await processor.sync_single_serie("S", ["/series/S/T1/S-S01E01.mp4"], result)

    assert result.created == 1
    assert writer.save_poster.call_count == guardados
    if guardados:
        writer.save_poster.assert_called_once_with(
            "id-1", PosterImage(b"avif", "image/avif")
        )
