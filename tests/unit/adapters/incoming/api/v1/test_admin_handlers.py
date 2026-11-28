"""Tests directos del handler admin_sync_endpoint (cobertura Adapters)."""

import asyncio
import importlib
import inspect
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi import HTTPException
from fastapi.routing import APIRoute
from src.administration.adapters.incoming import admin
from src.bootstrap.administration import catalog_sync

_ADMIN = "src.administration.adapters.incoming.admin"
_SRC = Path(__file__).resolve().parents[6] / "src"


_COMPOSICION = "src.bootstrap.administration"


def _llamar():
    uow = Mock()
    return admin.admin_sync_endpoint(uow=uow, sync=catalog_sync(uow))


def _sincronizar(execute=None):
    """Ejecuta el handler con dobles; devuelve (respuesta, metadata, posters)."""
    resultado = Mock()
    resultado.dict.return_value = {"processed": 5, "created": 2}
    metadata, posters = Mock(close=AsyncMock()), Mock(close=AsyncMock())
    caso = Mock(execute=execute or AsyncMock(return_value=resultado))
    with (
        patch(f"{_COMPOSICION}.SyncCatalogUseCase", return_value=caso),
        patch(f"{_COMPOSICION}.sync_clients", return_value=(metadata, posters)),
        patch("src.bootstrap.container.catalog_cache", return_value=Mock()),
    ):
        return _llamar(), metadata, posters


def _todas_las_rutas():
    rutas = []
    for fichero in sorted(_SRC.glob("*/adapters/incoming/*.py")):
        nombre = ".".join(fichero.relative_to(_SRC.parent).with_suffix("").parts)
        importado = importlib.import_module(nombre)
        router = getattr(importado, "router", None)
        rutas += [r for r in getattr(router, "routes", []) if isinstance(r, APIRoute)]
    return rutas


def test_ningun_endpoint_bloquea_el_event_loop():
    """A-08: el trabajo síncrono se ejecuta en el threadpool, no en el loop."""
    rutas = _todas_las_rutas()
    asincronos = [
        ruta.path for ruta in rutas if inspect.iscoroutinefunction(ruta.endpoint)
    ]

    assert len(rutas) > 50
    assert asincronos == []


def test_sincronizacion_cierra_sus_clientes_http():
    respuesta, metadata, posters = _sincronizar()

    assert respuesta == {"processed": 5, "created": 2}
    metadata.close.assert_awaited_once_with()
    posters.close.assert_awaited_once_with()


def test_los_clientes_se_cierran_aunque_falle_la_sincronizacion():
    metadata, posters = Mock(close=AsyncMock()), Mock(close=AsyncMock())
    caso = Mock(execute=AsyncMock(side_effect=RuntimeError("disco")))
    with (
        patch(f"{_COMPOSICION}.SyncCatalogUseCase", return_value=caso),
        patch(f"{_COMPOSICION}.sync_clients", return_value=(metadata, posters)),
        pytest.raises(RuntimeError),
    ):
        _llamar()

    metadata.close.assert_awaited_once_with()
    posters.close.assert_awaited_once_with()


def test_no_se_solapan_dos_sincronizaciones():
    solapada = []

    async def mientras_corre():
        with pytest.raises(HTTPException) as error:
            await asyncio.to_thread(_sincronizar)
        solapada.append(error.value.status_code)
        return Mock(dict=Mock(return_value={}))

    _sincronizar(execute=mientras_corre)

    assert solapada == [409]
    # El cerrojo se libera al terminar
    assert _sincronizar()[0] == {"processed": 5, "created": 2}
