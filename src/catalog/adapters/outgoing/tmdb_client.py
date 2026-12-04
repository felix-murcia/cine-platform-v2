"""Adaptador de salida TMDB (ADR-033)."""

import httpx

from src.catalog.adapters.outgoing.tmdb_format import to_metadata
from src.catalog.domain.ports.out.services import IMetadataProvider
from src.catalog.domain.titles import same_title
from src.shared.config import (
    ACCESS_TOKEN_TMDB_KEY,
    TMDB_API_URL,
    TMDB_IMAGE_URL,
    TRAILER_WATCH_URL,
)

_LANGUAGE = "es-ES"
_FALLBACK_LANGUAGE = "en-US"
_EXACT_MARGIN = 5


def _release_year(item: dict) -> str:
    return (item.get("release_date") or item.get("first_air_date") or "")[:4]


def _has_year(item: dict) -> bool:
    return _release_year(item).isdigit()


def _year_within(item: dict, wanted: int | None, margin: int) -> bool:
    if wanted is None:
        return True
    found = _release_year(item)
    return found.isdigit() and abs(int(found) - wanted) <= margin


def _has_title(item: dict, title: str) -> bool:
    keys = ("title", "name", "original_title", "original_name")
    return any(same_title(item.get(key), title) for key in keys)


def _best_match(results: list[dict], title: str, year: int | None) -> dict | None:
    """El título exacto manda; el año decide entre homónimos o parecidos."""
    exact = [r for r in results if _has_title(r, title)]
    # Un único exacto admite un año guardado erróneo, pero no cualquiera (162).
    if len(exact) == 1 and (
        not _has_year(exact[0]) or _year_within(exact[0], year, _EXACT_MARGIN)
    ):
        return exact[0]
    return next((r for r in exact or results if _year_within(r, year, 1)), None)


class TMDBMetadataAdapter(IMetadataProvider):
    """Sin credencial no consulta nada. Los errores HTTP se propagan."""

    def __init__(
        self,
        token: str = ACCESS_TOKEN_TMDB_KEY,
        api_url: str = TMDB_API_URL,
        image_url: str = TMDB_IMAGE_URL,
        watch_url: str = TRAILER_WATCH_URL,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._token = token
        self._api_url = api_url
        self._image_url = image_url
        self._watch_url = watch_url
        self._client = httpx.AsyncClient(
            timeout=15.0,
            transport=transport,
            headers={"Authorization": f"Bearer {token}"},
        )

    async def close(self):
        await self._client.aclose()

    async def _get(self, path: str, **params) -> dict:
        response = await self._client.get(f"{self._api_url}{path}", params=params)
        response.raise_for_status()
        return response.json()

    async def _find_id(
        self,
        title: str,
        imdb_id: str | None,
        is_serie: bool,
        year: int | None,
    ) -> int | None:
        if imdb_id:
            found = await self._get(f"/find/{imdb_id}", external_source="imdb_id")
            results = found.get("tv_results" if is_serie else "movie_results") or []
            if results:
                return results[0]["id"]
        kind = "tv" if is_serie else "movie"
        found = await self._get(f"/search/{kind}", query=title, language=_LANGUAGE)
        match = _best_match(found.get("results", []), title, year)
        return match["id"] if match else None

    async def fetch_metadata(
        self,
        title: str,
        imdb_id: str | None = None,
        media_type: str | None = None,
        year: int | None = None,
    ) -> dict | None:
        if not self._token:
            return None
        is_serie = media_type == "serie"
        tmdb_id = await self._find_id(title, imdb_id, is_serie, year)
        if tmdb_id is None:
            return None
        path = f"/{'tv' if is_serie else 'movie'}/{tmdb_id}"
        detail = await self._get(
            path,
            language=_LANGUAGE,
            append_to_response="videos,credits,external_ids",
            include_video_language="es,en",
        )
        if not detail.get("overview"):
            english = await self._get(path, language=_FALLBACK_LANGUAGE)
            detail["overview"] = english.get("overview")
        return to_metadata(detail, is_serie, self._image_url, self._watch_url)
