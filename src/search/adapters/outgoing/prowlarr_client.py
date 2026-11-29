"""Adaptador de salida Prowlarr - cliente HTTP del indexador de torrents."""

import logging
import re
from typing import cast

import httpx
from src.search.domain.errors import IndexerUnavailableError
from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService
from src.shared.config import PROWLARR_API_KEY, PROWLARR_URL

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


class ProwlarrIndexerAdapter(IIndexerService):
    """Cliente HTTP sincronico contra la API de Prowlarr (indexador de torrents)."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: int = 30,
    ):
        self._base_url = base_url or PROWLARR_URL
        self._api_key = api_key or PROWLARR_API_KEY
        self._client = httpx.Client(
            # Sin URL configurada httpx lanza TypeError aquí.
            base_url=cast(str, self._base_url),
            headers={"X-Api-Key": self._api_key, "Content-Type": "application/json"},
            timeout=timeout,
        )

    # --- IIndexerService -----------------------------------------------------

    def search(self, query: str, limit: int = 20) -> list[SearchResult]:
        if not self._api_key:
            raise ValueError("Falta la api_key de Prowlarr")
        if not query or not query.strip():
            return []
        try:
            resp = self._client.get(
                "/api/v1/search",
                params={"query": query, "type": "search", "limit": limit},
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:  # noqa: BLE001 - la traza publica la clave
            logger.error("Prowlarr search failed: %s", _describe(exc))
            raise IndexerUnavailableError(
                "Prowlarr no disponible", indexer="prowlarr"
            ) from None
        results: list[SearchResult] = []
        if isinstance(data, dict):
            items = data.get("results", [])
        elif isinstance(data, list):
            items = data
        else:
            items = []
        for item in items:
            categories = [
                c.get("name", "")
                for c in item.get("categories", [])
                if isinstance(c, dict)
            ]
            results.append(
                SearchResult(
                    guid=item.get("guid", ""),
                    title=item.get("title") or item.get("release", ""),
                    indexer=item.get("indexer") or item.get("source", "Unknown"),
                    size=item.get("size", 0),
                    seeders=item.get("seeders", 0),
                    leechers=item.get("leechers", 0),
                    magnet_url=item.get("magnetUrl"),
                    torrent_url=item.get("downloadUrl"),
                    publish_date=item.get("publishDate"),
                    categories=categories,
                    source="prowlarr",
                    language=_extract_language(
                        item.get("title") or item.get("release", "")
                    ),
                )
            )
        return results

    def health(self) -> bool:
        try:
            resp = self._client.get("/ping")
            return resp.status_code == 200
        except Exception as exc:  # noqa: BLE001 - la traza publica la clave
            logger.error("Prowlarr health check failed: %s", _describe(exc))
            return False
