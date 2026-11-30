"""Adaptador de salida - Servicio de posters (httpx + PIL)."""

import io
import logging
from typing import ClassVar

import httpx
import pillow_heif
from PIL import Image

from src.catalog.domain.ports.out.services.iposter_service import IPosterService
from src.shared.config import IMDB_ORIGIN

logger = logging.getLogger(__name__)

# Calidad AVIF: 60 es buen balance tamaño/calidad para pósters ~300x450px
_AVIF_QUALITY = 60
_AVIF_SPEED = 6

# Resolución máxima del póster almacenado (proporción 2:3 típica). Los pósters
# de IMDb llegan a 2000x3000: codificarlosa resolución completa tardaba minutos
# por imagen y guardaba ~1 MB por película en la BD.
_MAX_POSTER_SIZE = (400, 600)

# Desactivar límite de PIL para imágenes grandes (evita DecompressionBombWarning
# con pósters de alta resolución de IMDb).
Image.MAX_IMAGE_PIXELS = None


# Registrar opener AVIF con pillow_heif (Pillow no trae soporte AVIF nativo).
# pillow-heif >= 1.0 expone solo register_heif_opener(), que cubre AVIF.
# pillow-heif 0.22 expone register_avif_opener() y register_heif_opener() por
# separado; sin el primero, guardar con format="AVIF" falla con KeyError 'AVIF'.
def _register_openers(heif_module) -> None:
    register_avif = getattr(heif_module, "register_avif_opener", None)
    if callable(register_avif):
        register_avif()
    heif_module.register_heif_opener()


_register_openers(pillow_heif)


class PosterServiceAdapter(IPosterService):
    """Descarga un póster desde URL y lo convierte a AVIF."""

    _HEADERS: ClassVar[dict[str, str]] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ),
        "Referer": f"{IMDB_ORIGIN}/",
        "Accept": "image/avif,image/webp,image/*,*/*",
    }

    def __init__(self, timeout: float = 10.0):
        self._timeout = timeout
        self._client = httpx.AsyncClient(
            timeout=timeout, follow_redirects=True, headers=self._HEADERS
        )

    async def download_and_convert_to_avif(self, url: str) -> bytes | None:
        """Descarga y convierte a AVIF."""
        if not url:
            return None
        try:
            resp = await self._client.get(url)
            if resp.status_code != 200:
                logger.warning(
                    "PosterService: HTTP %d al descargar %s", resp.status_code, url
                )
                return None
            return self._to_avif(resp.content)
        except Exception as e:
            logger.warning(
                "PosterService: error descargando %s: %s", url, e, exc_info=True
            )
            return None

    def _to_avif(self, image_bytes: bytes) -> bytes | None:
        """Convierte bytes de imagen a AVIF."""
        if not image_bytes:
            return None
        # Detectar si ya es AVIF
        if b"avif" in image_bytes[4:12] or b"avis" in image_bytes[4:12]:
            return image_bytes
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                # draft() reduce la decodificación de JPEG a la escala pedida:
                # evita descomprimir 6 MP en memoria para luego reducirlos.
                img.draft("RGB", _MAX_POSTER_SIZE)
                if img.mode not in ("RGB", "RGBA"):
                    # Su perfil (p. ej. CMYK, ~0,5 MB) no describe el RGB resultante.
                    img.info.pop("icc_profile", None)
                if img.mode != "RGB":
                    img = img.convert("RGB")
                img.thumbnail(_MAX_POSTER_SIZE, Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format="AVIF", quality=_AVIF_QUALITY, speed=_AVIF_SPEED)
                return buf.getvalue()
        except Exception as e:
            logger.warning(
                "PosterService: no se pudo convertir a AVIF: %s", e, exc_info=True
            )
            return None

    async def close(self):
        await self._client.aclose()
