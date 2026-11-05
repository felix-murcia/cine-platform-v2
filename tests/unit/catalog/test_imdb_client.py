"""Tests unitarios para IMDBMetadataAdapter — caso límite: distinguir película vs serie.

Caso límite: la serie "12 Monkeys" (tvSeries) no debe confundirse con la película
homónima de 1995 (movie) al sincronizar el catálogo. El adaptador IMDb debe
filtrar los resultados de sugerencias por tipo de medio (media_type) para no
pegar la portada de la película a una serie.
"""
import asyncio
from unittest.mock import patch, AsyncMock

import pytest

from adapters.outgoing.services.imdb_client import IMDBMetadataAdapter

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
        "adapters.outgoing.services.imdb_client.httpx.AsyncClient", return_value=mock_client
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
