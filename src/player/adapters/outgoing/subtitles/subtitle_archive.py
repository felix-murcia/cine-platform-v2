"""Desempaqueta un subtítulo descargado (gzip, zip o texto plano)."""

import gzip
import io
import logging
import zipfile

logger = logging.getLogger(__name__)

_SUBTITLE_SUFFIXES = (".srt", ".vtt", ".ass")


def unpack_subtitle(raw: bytes) -> str:
    """Si no se puede descomprimir, se devuelve el contenido tal cual."""
    raw = _from_gzip(raw)
    raw = _from_zip(raw)
    return raw.decode("utf-8-sig", errors="replace")


def _from_gzip(raw: bytes) -> bytes:
    if raw[:2] != b"\x1f\x8b":
        return raw
    try:
        return gzip.decompress(raw)
    except (OSError, EOFError) as e:
        logger.debug("No se pudo descomprimir subtítulo gzip: %s", e)
        return raw


def _from_zip(raw: bytes) -> bytes:
    if raw[:2] != b"PK":
        return raw
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = [n for n in zf.namelist() if n.endswith(_SUBTITLE_SUFFIXES)]
            return zf.read(names[0]) if names else raw
    except (OSError, zipfile.BadZipFile, KeyError) as e:
        logger.debug("No se pudo extraer subtítulo de ZIP: %s", e)
        return raw
