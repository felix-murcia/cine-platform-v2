"""El script de sincronización compone el caso de uso completo."""

import asyncio
from unittest.mock import AsyncMock, Mock, patch

from scripts import sync_catalog
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)


def test_main_compone_y_ejecuta_la_sincronizacion():
    session = Mock()
    session.execute.return_value.scalar.return_value = 0
    execute = AsyncMock(return_value=SyncResult())
    with (
        patch.object(sync_catalog, "new_session", return_value=session),
        patch.object(sync_catalog, "metadata_provider"),
        patch.object(sync_catalog, "poster_service"),
        patch.object(sync_catalog, "catalog_cache"),
        patch.object(SyncCatalogUseCase, "execute", execute),
        patch("sqlalchemy.inspect"),
    ):
        asyncio.run(sync_catalog.main())

    execute.assert_awaited_once()
