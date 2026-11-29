"""Ritmo de las consultas de series contra IMDb (M-12)."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from src.catalog.application.services import serie_sync_processor as series


def _processor(reader, metadata):
    return series.SerieSyncProcessor(
        serie_reader=reader,
        serie_writer=Mock(),
        metadata_provider=metadata,
        filename_parser=Mock(parse_episode=Mock(return_value=None)),
        extract_category_from_path=lambda path: None,
        is_integrity_conflict=lambda exc: False,
        safe_rollback=lambda writer: None,
        request_delay_seconds=2.5,
        files=Mock(),
        poster_service=Mock(),
    )


def test_cada_consulta_de_serie_a_imdb_espera():
    reader = Mock(find_by_name=Mock(return_value=None))
    metadata = Mock(fetch_metadata=AsyncMock(return_value=None))

    with patch.object(series.asyncio, "sleep", new=AsyncMock()) as sleep:
        asyncio.run(_processor(reader, metadata).sync_single_serie("X", [], MagicMock()))

    sleep.assert_awaited_once_with(2.5)
