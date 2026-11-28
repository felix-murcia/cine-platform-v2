"""Hallazgo 80: los logs de los indexadores no llevan la URL ni la apikey."""

import logging
import traceback

import httpx
import pytest
from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter
from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
from src.search.domain.errors import IndexerUnavailableError

ADAPTERS = [JackettIndexerAdapter, ProwlarrIndexerAdapter]


def _failing(adapter_class):
    adapter = adapter_class(base_url="http://indexer", api_key="clave-secreta")
    adapter._client = httpx.Client(
        base_url="http://indexer",
        params={"apikey": "clave-secreta"},
        transport=httpx.MockTransport(lambda request: httpx.Response(500)),
    )
    return adapter


@pytest.mark.parametrize("adapter_class", ADAPTERS)
def test_una_busqueda_fallida_no_registra_la_clave(adapter_class, caplog):
    with pytest.raises(IndexerUnavailableError) as error:
        _failing(adapter_class).search("matrix")

    logging.getLogger("prueba").warning("fallo", exc_info=error.value)

    assert "clave-secreta" not in caplog.text
    assert "clave-secreta" not in "".join(traceback.format_exception(error.value))
    assert "HTTPStatusError 500" in caplog.text


@pytest.mark.parametrize("adapter_class", ADAPTERS)
def test_un_health_fallido_no_registra_la_clave(adapter_class, caplog):
    adapter = _failing(adapter_class)
    adapter._client.get = lambda *a, **k: (
        httpx.Client(transport=adapter._client._transport)
        .get("http://indexer/?apikey=clave-secreta")
        .raise_for_status()
    )

    assert adapter.health() is False
    assert "clave-secreta" not in caplog.text
    assert "HTTPStatusError 500" in caplog.text
