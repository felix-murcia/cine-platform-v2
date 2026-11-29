"""A qué dispositivos se puede enviar y qué se les puede pedir que abran."""

from ipaddress import ip_address
from urllib.parse import unquote, urlsplit

from src.player.domain.exceptions import CastFailedError, CastTargetNotAllowedError

STREAM_PATH = "/api/v1/stream/"


def ensure_local_device(host: str | None) -> None:
    """Solo IPs privadas: ni nombres, ni loopback, ni enlace local."""
    try:
        address = ip_address(host or "")
    except ValueError:
        raise CastTargetNotAllowedError("Destino fuera de la red local") from None
    excluded = (address.is_loopback, address.is_link_local, address.is_unspecified)
    if not address.is_private or any(excluded):
        raise CastTargetNotAllowedError("Destino fuera de la red local")


def ensure_own_stream(url: str) -> None:
    """Ruta de stream, relativa o servida desde una IP de la red local."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        raise CastTargetNotAllowedError("URL de stream no válida") from None
    path = unquote(parts.path)
    if not path.startswith(STREAM_PATH) or ".." in path.split("/"):
        raise CastTargetNotAllowedError("URL de stream no válida")
    if parts.scheme or parts.netloc:
        if parts.scheme not in ("http", "https"):
            raise CastTargetNotAllowedError("URL de stream no válida")
        ensure_local_device(host)


def device_stream_url(url: str, public_base_url: str) -> str:
    """URL que abre el dispositivo: no puede resolver por sí solo una ruta."""
    ensure_own_stream(url)
    if urlsplit(url).netloc:
        return url
    if not public_base_url:
        raise CastFailedError("Falta configurar CAST_PUBLIC_BASE_URL")
    return public_base_url.rstrip("/") + url
