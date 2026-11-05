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


def test_registra_avif_opener_cuando_la_version_lo_expone() -> None:
    """Regresión: pillow-heif 0.22 exige register_avif_opener para guardar AVIF."""
    from adapters.outgoing.services.poster_service import _register_openers

    calls: list[str] = []

    class FakePillowHeif:
        def register_avif_opener(self) -> None:
            calls.append("avif")

        def register_heif_opener(self) -> None:
            calls.append("heif")

    _register_openers(FakePillowHeif())

    assert calls == ["avif", "heif"]


def test_registra_heif_opener_sin_register_avif_opener() -> None:
    from adapters.outgoing.services.poster_service import _register_openers

    calls: list[str] = []

    class FakePillowHeif:
        def register_heif_opener(self) -> None:
            calls.append("heif")

    _register_openers(FakePillowHeif())

    assert calls == ["heif"]
