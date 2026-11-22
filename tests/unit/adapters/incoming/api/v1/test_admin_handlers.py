"""Tests directos del handler admin_sync_endpoint (cobertura Adapters)."""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from adapters.incoming.api.v1.admin import admin_sync_endpoint
from adapters.outgoing.repositories.postgresql.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from sqlalchemy.orm import Session


class _FakeSession(Session):
    pass


@pytest.mark.asyncio
async def test_admin_sync_endpoint_exito():
    session = _FakeSession()
    uow = SqlAlchemyUnitOfWork(session)
    fake_result = Mock()
    fake_result.dict.return_value = {"processed": 5, "created": 2}
    with patch("adapters.incoming.api.v1.admin.SyncCatalogUseCase",
               return_value=Mock(execute=AsyncMock(return_value=fake_result))), patch(
        "adapters.incoming.api.v1.admin.IMDBMetadataAdapter", return_value=Mock()
    ), patch(
        "adapters.incoming.api.v1.admin.MediaFilenameParser", return_value=Mock()
    ), patch(
        "adapters.incoming.api.v1.admin.poster_service", return_value=Mock()
    ):
        res = await admin_sync_endpoint(uow=uow)
    assert res == {"processed": 5, "created": 2}
