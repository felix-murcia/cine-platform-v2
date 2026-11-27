"""M-01: la sincronización invalida la caché después del commit."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def test_sync_invalida_la_cache_despues_del_commit(client):
    orden = MagicMock()
    resultado = MagicMock()
    resultado.dict.return_value = {}
    caso = MagicMock()
    caso.return_value.execute = AsyncMock(return_value=resultado)

    with (
        patch("src.administration.adapters.incoming.admin.SyncCatalogUseCase", caso),
        patch("sqlalchemy.orm.Session.commit", orden.commit),
        patch("src.bootstrap.container.catalog_cache", return_value=orden.cache),
    ):
        response = client.post("/api/v1/admin/sync")

    assert response.status_code == 201, response.text
    nombres = [llamada[0] for llamada in orden.mock_calls]
    assert "cache.invalidate_all" in nombres
    assert nombres.index("commit") < nombres.index("cache.invalidate_all")
