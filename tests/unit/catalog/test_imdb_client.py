"""Tests unitarios para IMDBMetadataAdapter — caso límite: distinguir película vs serie.

Caso límite: la serie "12 Monkeys" (tvSeries) no debe confundirse con la película
homónima de 1995 (movie) al sincronizar el catálogo. El adaptador IMDb debe
filtrar los resultados de sugerencias por tipo de medio (media_type) para no
pegar la portada de la película a una serie.
"""
import asyncio
import httpx
from unittest.mock import patch, AsyncMock

import pytest

from src.catalog.adapters.outgoing.imdb_client import IMDBMetadataAdapter

_SUGGESTIONS_12_MONKEYS = (
    "imdb$12Monkeys({\"d\":["
    "{\"qid\":\"movie\",\"id\":\"tt0110912\",\"l\":\"12 Monkeys\",\"y\":\"1995\"},"
    "{\"qid\":\"tvSeries\",\"id\":\"tt2075238\",\"l\":\"12 Monkeys\",\"y\":\"2015\"}"
    "]})"
)


def _make_adapter(suggestions_text: str) -> IMDBMetadataAdapter:
    """Construye un adaptador con el cliente HTTP mockeado para devolver suggestions."""
    mock_client = AsyncMock()
    mock_response = AsyncMock()
    mock_response.text = suggestions_text
    mock_response.raise_for_status.return_value = None
    mock_client.get.return_value = mock_response

    with patch(
        "src.catalog.adapters.outgoing.imdb_client.httpx.AsyncClient", return_value=mock_client
    ):
        return IMDBMetadataAdapter()


class TestIMDBMetadataAdapterMediaType:
    """El adaptador IMDb debe distinguir película vs serie para no mezclar portadas."""

    @pytest.mark.asyncio
    async def test_find_imdb_item_serie_deve_preferir_tvSeries_sobre_movie(self):
        """Al buscar una serie (media_type='serie'), _find_imdb_item debe devolver
        el resultado tvSeries, no la película homónima (qid='movie').

        Sin este filtro, la serie "12 Monkeys" obtiene la poster de la película de 1995.
        """
        adapter = _make_adapter(_SUGGESTIONS_12_MONKEYS)

        item = await adapter._find_imdb_item("12 Monkeys", media_type="serie")

        assert item is not None, "Se esperaba encontrar la serie 12 Monkeys"
        assert item.get("qid") == "tvSeries", (
            f"Se esperaba qid='tvSeries' para la serie, se obtuvo {item.get('qid')!r}. "
            "El filtro por media_type no está excluyendo la película homónima."
        )
        assert item.get("id") == "tt2075238"

    @pytest.mark.asyncio
    async def test_find_imdb_item_movie_deve_preferir_movie_sobre_tvSeries(self):
        """Al buscar una película (media_type='movie'), _find_imdb_item debe devolver
        el resultado movie, no la serie homónima."""
        adapter = _make_adapter(_SUGGESTIONS_12_MONKEYS)

        item = await adapter._find_imdb_item("12 Monkeys", media_type="movie")

        assert item is not None, "Se esperaba encontrar la película 12 Monkeys"
        assert item.get("qid") == "movie", (
            f"Se esperaba qid='movie' para la película, se obtuvo {item.get('qid')!r}."
        )
        assert item.get("id") == "tt0110912"

    @pytest.mark.asyncio
    async def test_find_imdb_item_sin_media_type_mantiene_comportamiento_actual(self):
        """Sin media_type, el comportamiento por defecto no debe devolver series
        (compatibilidad hacia atrás con el filtro original que solo aceptaba movie/tvMovie)."""
        adapter = _make_adapter(_SUGGESTIONS_12_MONKEYS)

        item = await adapter._find_imdb_item("12 Monkeys")

        assert item is not None
        assert item.get("qid") == "movie", (
            f"Sin media_type se esperaba qid='movie' (comportamiento original), "
            f"se obtuvo {item.get('qid')!r}."
        )

    def test_fetch_metadata_acepta_parametro_media_type(self):
        """fetch_metadata debe aceptar media_type como parámetro opcional sin romper la firma existente."""
        adapter = IMDBMetadataAdapter()
        # media_type opcional: llamar sin él no debe lanzar TypeError
        assert adapter.fetch_metadata.__code__.co_argcount >= 2
        # El parámetro opcional debe existir en la firma
        import inspect

        sig = inspect.signature(adapter.fetch_metadata)
        assert "media_type" in sig.parameters, (
            "fetch_metadata debe exponer un parámetro media_type para distinguir película/serie."
        )


class TestIMDBMetadataAdapterBackoff:
    """Backoff exponencial ante bloqueo de IMDb (403/429).

    Cuando IMDb bloquea, el adaptador debe reintentar con espera creciente
    (5s, 10s, 20s) y, si agota los reintentos, retornar None para que
    sync_catalog guarde la película como local sin romperse.
    """

    @pytest.mark.asyncio
    async def test_backoff_reintenta_403_y_entonces_exito(self, monkeypatch):
        """HTTP 403 en el primer intento, 200 en el segundo: retorna la respuesta."""
        monkeypatch.setattr(
            "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
        )
        adapter = IMDBMetadataAdapter()
        calls = {"n": 0}

        async def fetch():
            calls["n"] += 1
            if calls["n"] == 1:
                request = httpx.Request("GET", "http://example.com")
                response = httpx.Response(403, request=request)
                raise httpx.HTTPStatusError("forbidden", request=request, response=response)
            return httpx.Response(200, text="ok", request=httpx.Request("GET", "http://example.com"))

        resp = await adapter._fetch_with_backoff(fetch)

        assert resp is not None
        assert resp.status_code == 200
        assert calls["n"] == 2

    @pytest.mark.asyncio
    async def test_backoff_agota_403_retorna_none(self, monkeypatch):
        """Tres HTTP 403 seguidos: retorna None tras agotar reintentos."""
        monkeypatch.setattr(
            "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
        )
        adapter = IMDBMetadataAdapter()
        calls = {"n": 0}

        async def fetch_403():
            calls["n"] += 1
            request = httpx.Request("GET", "http://example.com")
            response = httpx.Response(403, request=request)
            raise httpx.HTTPStatusError("forbidden", request=request, response=response)

        resp = await adapter._fetch_with_backoff(fetch_403)

        assert resp is None
        assert calls["n"] == 3

    @pytest.mark.asyncio
    async def test_backoff_agota_429_retorna_none(self, monkeypatch):
        """HTTP 429 también se considera bloqueo y se reintenta."""
        monkeypatch.setattr(
            "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
        )
        adapter = IMDBMetadataAdapter()
        calls = {"n": 0}

        async def fetch_429():
            calls["n"] += 1
            request = httpx.Request("GET", "http://example.com")
            response = httpx.Response(429, request=request)
            raise httpx.HTTPStatusError("too many", request=request, response=response)

        resp = await adapter._fetch_with_backoff(fetch_429)

        assert resp is None
        assert calls["n"] == 3

    @pytest.mark.asyncio
    async def test_backoff_401_no_reintenta(self, monkeypatch):
        """HTTP 401 no es un código de bloqueo: no se reintenta, retorna None."""
        monkeypatch.setattr(
            "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
        )
        adapter = IMDBMetadataAdapter()
        calls = {"n": 0}

        async def fetch_401():
            calls["n"] += 1
            request = httpx.Request("GET", "http://example.com")
            response = httpx.Response(401, request=request)
            raise httpx.HTTPStatusError("unauthorized", request=request, response=response)

        resp = await adapter._fetch_with_backoff(fetch_401)

        assert resp is None
        assert calls["n"] == 1

    @pytest.mark.asyncio
    async def test_fetch_metadata_retorna_none_cuando_imdb_bloqueado(self, monkeypatch):
        """fetch_metadata retorna None (fallback local) cuando IMDb está bloqueado."""
        monkeypatch.setattr(
            "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
        )
        adapter = IMDBMetadataAdapter()

        async def fetch_403(*args, **kwargs):
            request = httpx.Request("GET", "http://example.com")
            response = httpx.Response(403, request=request)
            raise httpx.HTTPStatusError("forbidden", request=request, response=response)

        with patch.object(adapter._client, "get", side_effect=fetch_403):
            resultado = await adapter.fetch_metadata("Cualquier película")

        assert resultado is None

