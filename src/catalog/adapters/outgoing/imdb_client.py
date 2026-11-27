"""Adaptador de salida IMDB — cliente HTTP contra GraphQL API de IMDB.

Drop-in replacement del antiguo OMDBMetadataAdapter.
Devuelve el mismo formato de campos (Title, Year, Genre, etc.) para
compatibilidad con el resto de la aplicación.
"""

import asyncio
import json
import logging
import urllib.parse

import httpx

from src.catalog.adapters.outgoing.imdb_format import to_omdb_format
from src.catalog.adapters.outgoing.imdb_suggestions import (
    best_suggestion,
    parse_suggestions,
)
from src.catalog.domain.ports.out.services import IMetadataProvider
from src.shared.config import IMDB_LANGUAGE

_GRAPHQL_URL = "https://graphql.imdb.com/"
_SUGGESTIONS_URL = "https://v2.sg.media-imdb.com/suggests/{letter}/{title}.json"

_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.imdb.com",
    "Referer": "https://www.imdb.com/",
}

_GRAPHQL_QUERY = """
query GetTitle($id: ID!) {
  title(id: $id) {
    titleText { text }
    originalTitleText { text }
    releaseYear { year endYear }
    releaseDate { day month year }
    titleType { text }
    spokenLanguages { spokenLanguages { text } }
    countriesOfOrigin { countries { text } }
    plot { plotText { plainText } }
    ratingsSummary { aggregateRating voteCount }
    genres { genres { text } }
    runtime { seconds }
    certificate { rating }
    metacritic { metascore { score } }
    lifetimeGross(boxOfficeArea: WORLDWIDE) { total { amount currency } }
    prestigiousAwardSummary { nominations wins }
    primaryImage { url }
    directors: credits(first: 10, filter: { categories: ["director"] }) {
      edges { node { name { nameText { text } } } }
    }
    writers: credits(first: 10, filter: { categories: ["writer"] }) {
      edges { node { name { nameText { text } } } }
    }
    cast: credits(first: 20, filter: { categories: ["actor", "actress"] }) {
      edges { node { name { nameText { text } } } }
    }
  }
}
"""


# Reintentos con backoff exponencial ante bloqueo de IMDb (403/429).
# Espera 5s, 10s, 20s entre reintentos (configurable en tests).
_MAX_RETRIES = 3
_BACKOFF_BASE_SECONDS = 5  # 5 segundos
_BACKOFF_MULTIPLIER = 2
_BLOCKED_STATUS_CODES = {403, 429}

logger = logging.getLogger(__name__)


class IMDBMetadataAdapter(IMetadataProvider):
    """Cliente HTTP asíncrono contra GraphQL API de IMDB.

    Compatible con IMetadataProvider: fetch_metadata(title, imdb_id) -> Dict
    con las mismas claves que OMDB (Title, Year, Genre, Poster, etc.).
    """

    def __init__(self, api_key: str | None = None, language: str | None = None):
        self._api_key = api_key
        self._language = language if language is not None else IMDB_LANGUAGE
        self._client = httpx.AsyncClient(timeout=15.0, headers=_HEADERS)

    async def close(self):
        await self._client.aclose()

    def is_available(self) -> bool:
        return True

    async def _fetch_with_backoff(self, fetch) -> httpx.Response | None:
        """Ejecuta una petición HTTP con backoff exponencial ante 403/429.

        Si IMDb bloquea (403/429), reintentá hasta _MAX_RETRIES veces
        esperando 5s, 10s, 20s (configurable en tests). Si agota los
        reintentos o hay otro error, retorna None para que el llamador
        use el fallback local.
        """
        delay = _BACKOFF_BASE_SECONDS
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                resp = await fetch()
                return resp
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status in _BLOCKED_STATUS_CODES and attempt < _MAX_RETRIES:
                    logger.warning(
                        "[IMDB] bloqueado HTTP %s, intento %d/%d, reintentando en %ds",
                        status,
                        attempt,
                        _MAX_RETRIES,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    delay *= _BACKOFF_MULTIPLIER
                    continue
                logger.warning("[IMDB] error definitivo HTTP %s", status)
                return None
            except httpx.RequestError as e:
                logger.warning("[IMDB] error de red: %s", e)
                return None
        return None

    async def fetch_metadata(
        self,
        title: str,
        imdb_id: str | None = None,
        media_type: str | None = None,
        year: int | None = None,
    ) -> dict | None:
        if imdb_id:
            return await self._fetch_by_imdb_id(imdb_id)
        return await self._fetch_by_title(title, media_type=media_type, year=year)

    async def _fetch_by_imdb_id(self, imdb_id: str) -> dict | None:
        async def _fetch() -> httpx.Response:
            resp = await self._client.post(
                _GRAPHQL_URL,
                json={"query": _GRAPHQL_QUERY, "variables": {"id": imdb_id}},
            )
            resp.raise_for_status()
            return resp

        resp = await self._fetch_with_backoff(_fetch)
        if resp is None:
            return None

        body = resp.json()
        if "errors" in body:
            logger.warning("[IMDB] GraphQL errors para %s: %s", imdb_id, body["errors"])
            return None

        raw = (body.get("data") or {}).get("title")
        if not raw:
            return None

        return self._to_omdb_format(raw, imdb_id)

    async def _fetch_by_title(
        self, title: str, media_type: str | None = None, year: int | None = None
    ) -> dict | None:
        # 1. Buscar sugerencias
        item = await self._find_imdb_item(title, media_type=media_type, year=year)
        if not item:
            return None
        # 2. Construir metadatos desde la respuesta de sugerencias
        imdb_id = item.get("id", "")
        if not imdb_id:
            return None
        return self._build_metadata_from_suggestion(item, imdb_id)

    async def _find_imdb_item(
        self,
        title: str,
        media_type: str | None = None,
        year: int | None = None,
    ) -> dict | None:
        letter = title[0].lower()
        encoded = urllib.parse.quote(title)
        url = _SUGGESTIONS_URL.format(letter=letter, title=encoded)

        async def _fetch() -> httpx.Response:
            resp = await self._client.get(url)
            resp.raise_for_status()
            return resp

        resp = await self._fetch_with_backoff(_fetch)
        if resp is None:
            return None

        try:
            results = parse_suggestions(resp.text)
        except json.JSONDecodeError:
            logger.warning("[IMDB] JSON-P parse error for '%s'", title)
            return None
        return best_suggestion(results, title, media_type, year)

    @staticmethod
    def _build_metadata_from_suggestion(item: dict, imdb_id: str) -> dict:
        """Construye metadatos en formato OMDB desde un ítem de sugerencias de IMDb."""
        raw_poster = item.get("i", "N/A")
        if isinstance(raw_poster, list):
            poster_url = raw_poster[0] if raw_poster else "N/A"
        else:
            poster_url = raw_poster
        year = item.get("y", "N/A")
        title_text = item.get("l", "N/A")
        qid = item.get("qid", "")
        omdb_type = "series" if "Series" in qid or "tvSeries" in qid else "movie"

        return {
            "Title": title_text,
            "Year": str(year) if year != "N/A" else None,
            "Rated": None,
            "Released": None,
            "Runtime": None,
            "Genre": None,
            "Director": None,
            "Writer": None,
            "Actors": None,
            "Plot": None,
            "Language": None,
            "Country": None,
            "Awards": None,
            "Poster": poster_url,
            "Trailer": None,
            "Ratings": [],
            "Metascore": None,
            "imdbRating": None,
            "imdbVotes": None,
            "imdbID": imdb_id,
            "Type": omdb_type,
            "DVD": None,
            "BoxOffice": None,
            "Production": None,
            "Website": None,
            "Response": "True",
        }

    _to_omdb_format = staticmethod(to_omdb_format)
