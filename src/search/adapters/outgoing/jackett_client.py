"""Adaptador de salida Jackett - cliente HTTP del indexador de torrents."""

import logging
import re
from typing import cast

import httpx
from src.search.domain.errors import IndexerUnavailableError
from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService
from src.shared.config import JACKETT_URL

logger = logging.getLogger(__name__)

# Detección de idioma en títulos (replica la lógica de legacy)
LANGUAGE_PATTERNS = {
    "Español": [r"\bSPANISH\b", r"\bSPA\b", r"\bCASTELLANO\b", r"\bESPAÑOL\b"],
    "Latino": [r"\bLATIN\b", r"\bLATINO\b", r"\bLAT\b"],
    "Inglés": [r"\bENGLISH\b", r"\bENG\b", r"\bINGLÉS\b", r"\bINGLES\b"],
}


def _extract_language(title: str | None) -> str | None:
    """Detecta el idioma de un título de torrent.

    Replica la lógica de legacy: inspecciona el título en busca de
    patrones de idioma y devuelve el primer idioma detectado, o None
    si no se encuentra ninguno.
    """
    if not title:
        return None
    title_upper = title.upper()
    detected = []
    for lang, patterns in LANGUAGE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, title_upper, re.IGNORECASE):
                if lang not in detected:
                    detected.append(lang)
                break
    if len(detected) == 1:
        return detected[0]
    if len(detected) > 1:
        return "Multiidioma"
    return None


def _describe(exc: Exception) -> str:
    """Sin mensaje ni traza: httpx incluye en ellos la URL con la apikey."""
    status = getattr(getattr(exc, "response", None), "status_code", "")
    return f"{type(exc).__name__} {status}".strip()


def _leechers(item: dict) -> int:
    """`Peers` de Jackett es el total: seeders más leechers."""
    peers = item.get("Peers")
    if peers is None:
        return item.get("Leechers") or 0
    return max(peers - (item.get("Seeders") or 0), 0)


class JackettIndexerAdapter(IIndexerService):
    """Cliente HTTP sincronico contra la API de Jackett (indexador de torrents)."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: int = 20,
    ):
        self._base_url = base_url or JACKETT_URL
        self._api_key = api_key
        self._client = httpx.Client(
            # Sin URL configurada httpx lanza TypeError aquí.
            base_url=cast(str, self._base_url),
            params={"apikey": self._api_key},
            headers={"Content-Type": "application/json"},
            timeout=timeout,
            follow_redirects=True,
        )

    # --- IIndexerService -----------------------------------------------------

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        if not self._api_key:
            raise ValueError("Falta la api_key de Jackett")
        if not query or not query.strip():
            return []
        try:
            resp = self._client.get(
                "/api/v2.0/indexers/all/results",
                params={"t": "search", "q": query, "limit": limit},
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:  # noqa: BLE001 - la traza publica la clave
            logger.error("Jackett search failed: %s", _describe(exc))
            raise IndexerUnavailableError(
                "Jackett no disponible", indexer="jackett"
            ) from None
        results: list[SearchResult] = []
        for item in data.get("Results", []):
            results.append(
                SearchResult(
                    guid=item.get("Guid"),
                    title=item.get("Title"),
                    indexer=item.get("Tracker"),
                    size=item.get("Size", 0),
                    seeders=item.get("Seeders", 0),
                    leechers=_leechers(item),
                    magnet_url=item.get("MagnetUri"),
                    torrent_url=item.get("DownloadUri"),
                    publish_date=item.get("PublishDate"),
                    categories=[str(item.get("Category"))]
                    if item.get("Category") is not None
                    else [],
                    source="jackett",
                    language=_extract_language(item.get("Title")),
                )
            )
        return results

    def health(self) -> bool:
        try:
            resp = self._client.get("/")
            return resp.status_code == 200
        except Exception as exc:  # noqa: BLE001 - la traza publica la clave
            logger.error("Jackett health check failed: %s", _describe(exc))
            return False
