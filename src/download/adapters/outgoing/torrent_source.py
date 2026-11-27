"""Convierte el origen de un torrent en argumentos de torrent-add."""

import base64

import httpx
from src.download.domain.exceptions import DownloadClientError

_REDIRECTS = (301, 302, 307, 308)
_TIMEOUT = 30
_HEADERS = {"User-Agent": "Mozilla/5.0"}


class TorrentSourceError(DownloadClientError):
    """El sitio de origen no entrega el .torrent."""


def source_arguments(source: str) -> dict[str, str]:
    """magnet y URL se resuelven; el resto es metainfo o ruta local."""
    if source.startswith("magnet:"):
        return {"filename": source}
    if source.startswith("http"):
        return _from_url(source)
    return {"metainfo": source}


def _from_url(url: str) -> dict[str, str]:
    """Sin seguir redirecciones: Prowlarr y Jackett redirigen a magnet:."""
    response = _get(url, follow_redirects=False)
    if response.status_code in _REDIRECTS:
        return _from_redirect(url, response.headers.get("Location", ""))
    _reject_forbidden(response, url)
    if response.status_code != 200:
        response.raise_for_status()
    elif str(response.url).startswith("magnet:"):
        return {"filename": str(response.url)}
    return _metainfo(response.content)


def _from_redirect(url: str, location: str) -> dict[str, str]:
    if location.startswith("magnet:"):
        return {"filename": location}
    if not location.startswith("http"):
        return {"filename": url}
    response = _get(location)
    _reject_forbidden(response, location)
    response.raise_for_status()
    return _metainfo(response.content)


def _get(url: str, **options):
    return httpx.get(url, timeout=_TIMEOUT, headers=_HEADERS, **options)


def _reject_forbidden(response, url: str) -> None:
    if response.status_code == 403:
        raise TorrentSourceError(
            "El sitio requiere autenticación para descargar el .torrent "
            f"({url[:60]}). Usa un enlace magnet o configura las credenciales "
            "del indexador en Prowlarr/Jackett."
        )


def _metainfo(content: bytes) -> dict[str, str]:
    return {"metainfo": base64.b64encode(content).decode("utf-8")}
