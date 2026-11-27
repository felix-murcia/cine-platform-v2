"""Ramas de error de la sincronización de series."""

from unittest.mock import AsyncMock

import pytest

from tests.support.catalog_readers import cargar, lector_series
from tests.unit.catalog.test_serie_sync_processor import _make_processor

from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Serie

FILES = ["/series/Dark/S01/Dark-S01E01.mp4"]


def _conflicting_processor(existing_after_conflict, update_error=None):
    reader = lector_series()
    cargar(reader, [])
    processor, mocks = _make_processor(
        serie_reader=reader, is_integrity_conflict=lambda e: True
    )
    mocks["metadata"].fetch_metadata = AsyncMock(side_effect=RuntimeError("red"))

    def save(_serie):
        cargar(reader, existing_after_conflict)
        raise RuntimeError("duplicada")

    mocks["serie_writer"].save.side_effect = save
    mocks["serie_writer"].update.side_effect = update_error
    return processor, mocks["serie_writer"]


@pytest.mark.asyncio
async def test_conflicto_puebla_la_serie_que_ya_existia():
    existing = Serie(id="s1", name="Dark", episodes=[])
    processor, writer = _conflicting_processor([existing])
    result = SyncResult()

    await processor.sync_single_serie("Dark", FILES, result)

    writer.update.assert_called_once_with(existing)
    assert (result.updated, result.skipped, result.imdb_failures) == (1, 1, 1)
    assert result.errors == [{"file": "Dark", "error": "duplicada"}]


@pytest.mark.asyncio
async def test_conflicto_con_fallo_al_actualizar_se_cuenta_como_omitida():
    existing = Serie(id="s1", name="Dark", episodes=[])
    processor, _ = _conflicting_processor([existing], RuntimeError("otro"))
    result = SyncResult()

    await processor.sync_single_serie("Dark", FILES, result)

    assert (result.updated, result.skipped) == (0, 1)
