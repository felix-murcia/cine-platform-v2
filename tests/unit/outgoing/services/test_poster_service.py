"""Tests del adaptador de pósters: descarga y conversión a AVIF.

Regresión: `pillow_heif` >= 1.0 eliminó `register_avif_opener`; el módulo
fallaba al importarse y bloqueaba el arranque del contenedor y la
recolección de toda la suite de tests.
"""
import io
from unittest.mock import AsyncMock

import httpx
import pytest
from PIL import Image

from adapters.outgoing.services.poster_service import PosterServiceAdapter


def _jpeg_bytes(width: int = 32, height: int = 48) -> bytes:
    image = Image.new("RGB", (width, height), color=(120, 30, 200))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def _adapter_with_response(response: httpx.Response) -> PosterServiceAdapter:
    adapter = PosterServiceAdapter()
    adapter._client = AsyncMock()
    adapter._client.get.return_value = response
    return adapter


class TestPosterServiceAdapter:
    @pytest.mark.asyncio
    async def test_convierte_jpeg_descargado_a_avif(self) -> None:
        adapter = _adapter_with_response(httpx.Response(200, content=_jpeg_bytes()))

        result = await adapter.download_and_convert_to_avif("https://example.com/poster.jpg")

        assert result is not None
        assert result[4:8] == b"ftyp"
        assert b"avif" in result[8:16]

    @pytest.mark.asyncio
    async def test_devuelve_none_si_la_descarga_falla(self) -> None:
        adapter = _adapter_with_response(httpx.Response(404))

        result = await adapter.download_and_convert_to_avif("https://example.com/poster.jpg")

        assert result is None

    @pytest.mark.asyncio
    async def test_devuelve_none_si_la_url_esta_vacia(self) -> None:
        adapter = _adapter_with_response(httpx.Response(200, content=_jpeg_bytes()))

        result = await adapter.download_and_convert_to_avif("")

        assert result is None
