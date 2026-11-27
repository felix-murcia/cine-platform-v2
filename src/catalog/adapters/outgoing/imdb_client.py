"""Adaptador de salida IMDB — cliente HTTP contra GraphQL API de IMDB.

Drop-in replacement del antiguo OMDBMetadataAdapter.
Devuelve el mismo formato de campos (Title, Year, Genre, etc.) para
compatibilidad con el resto de la aplicación.
"""

import asyncio
import json
import logging
import re
import urllib.parse

import httpx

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
    releaseYear { year }
    plot { plotText { plainText } }
    ratingsSummary { aggregateRating voteCount }
    genres { genres { text } }
    runtime { seconds }
    primaryImage { url }
    directors: credits(first: 10, filter: { categories: ["director"] }) {
      edges { node { name { nameText { text } } } }
    }
    cast: credits(first: 20, filter: { categories: ["actor", "actress"] }) {
      edges { node { name { nameText { text } } } }
    }
  }
}
"""

_MONTH_NAMES = [
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]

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

        # IMDb suggestions API returns JSON-P format: imdb$Titulo({...})
        text = resp.text.strip()
        text = text.removeprefix("imdb$")
        # Find the opening { of the JSON object
        open_idx = text.find("{")
        close_idx = text.rfind("}")
        if open_idx >= 0 and close_idx > open_idx:
            text = text[open_idx : close_idx + 1]

        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            logger.warning("[IMDB] JSON-P parse error for '%s'", title)
            return None

        results = data.get("d", [])
        if not results:
            return None

        def _normalize(s: str) -> str:
            return re.sub(r"[^a-z0-9]", "", s.lower())

        def _title_matches(candidate: str, searched: str) -> bool:
            c, s = _normalize(candidate), _normalize(searched)
            if c == s:
                return True
            for article in ("the", "a", "an", "el", "la", "los", "las"):
                if c.startswith(article) and c[len(article) :] == s:
                    return True
                if s.startswith(article) and s[len(article) :] == c:
                    return True
            return False

        def _qid_allowed(qid: str, media_type: str | None) -> bool:
            """Devuelve True si el qid de IMDb corresponde al tipo de medio buscado.

            IMDb usa qid como identificador de tipo: "movie" (película), "tvMovie"
            (telepelícula), "tvSeries" (serie), "tvMiniSeries" (miniserie), etc.
            Sin media_type se conserva el comportamiento original (solo películas).
            """
            if media_type == "movie":
                return qid in {"movie", "tvMovie"}
            if media_type == "serie":
                return qid in {"tvSeries", "tvMiniSeries", "tvSpecial"}
            # media_type None: comportamiento original (solo películas/telepelículas)
            return qid in {"movie", "tvMovie"}

        def _year_matches(item_year: str | None, wanted: int | None) -> bool:
            """Devuelve True si el año del ítem coincide con el año buscado (tolerante).

            - Si wanted es None: acepta cualquier año.
            - Si wanted es absurdo (< 1900 o > 2030): ignora el filtro de año.
            - Si wanted es razonable: tolerancia ±1 año.
            """
            if wanted is None:
                return True
            # Año absurdo en BD (parser error) → no filtrar por año
            if wanted < 1900 or wanted > 2030:
                return True
            if not item_year:
                return False
            try:
                item_y = int(str(item_year).split("–")[0].strip())
                return abs(item_y - wanted) <= 1
            except (TypeError, ValueError):
                return False

        best_match = None
        for item in results:
            qid = item.get("qid", "")
            if not _qid_allowed(qid, media_type):
                continue
            if not _year_matches(item.get("y"), year):
                continue
            item_title = item.get("l", "")
            if _title_matches(item_title, title):
                return item
            if best_match is None:
                best_match = item

        return best_match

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

    def _to_omdb_format(self, raw: dict, imdb_id: str) -> dict:
        def _join_credits(key):
            return (
                ", ".join(
                    e["node"]["name"]["nameText"]["text"]
                    for e in (raw.get(key) or {}).get("edges") or []
                    if e.get("node", {}).get("name", {}).get("nameText", {}).get("text")
                )
                or "N/A"
            )

        def _join_list(obj, list_key, item_key):
            items = (obj or {}).get(list_key) or []
            valores = []
            for i in items:
                if isinstance(i, dict):
                    v = i.get(item_key)
                elif isinstance(i, str):
                    v = i
                else:
                    continue
                if v:
                    valores.append(v)
            return ", ".join(valores) or "N/A"

        title_type = (raw.get("titleType") or {}).get("text", "")
        omdb_type = "series" if "Series" in title_type else "movie"

        ry = raw.get("releaseYear") or {}
        year = ry.get("year")
        year_str = str(year) if year else "N/A"
        if ry.get("endYear"):
            year_str = f"{year}–{ry['endYear']}"

        rd = raw.get("releaseDate") or {}
        released = "N/A"
        if rd.get("year") and rd.get("month") and rd.get("day"):
            month_name = (
                _MONTH_NAMES[rd["month"]]
                if 1 <= rd["month"] <= 12
                else str(rd["month"])
            )
            released = f"{rd['day']:02d} {month_name} {rd['year']}"

        rt = raw.get("runtime") or {}
        runtime = (
            (rt.get("displayableProperty") or {})
            .get("value", {})
            .get("plainText", "N/A")
        )
        if runtime == "N/A" and rt.get("seconds"):
            mins = rt["seconds"] // 60
            runtime = f"{mins} min"

        rating_summary = raw.get("ratingsSummary") or {}
        imdb_rating = rating_summary.get("aggregateRating")
        imdb_votes = rating_summary.get("voteCount")

        mc = (raw.get("metacritic") or {}).get("metascore") or {}
        metascore = mc.get("score")

        ratings = []
        if imdb_rating:
            ratings.append(
                {"Source": "Internet Movie Database", "Value": f"{imdb_rating}/10"}
            )
        if metascore:
            ratings.append({"Source": "Metacritic", "Value": f"{metascore}/100"})

        poster_url = (raw.get("primaryImage") or {}).get("url", "N/A")
        if poster_url != "N/A" and "._V1_." in poster_url:
            poster_url = poster_url.replace("._V1_.", "._V1_SX500.")

        gross = (raw.get("lifetimeGross") or {}).get("total") or {}
        box_office = "N/A"
        if gross.get("amount"):
            box_office = f"${gross['amount']:,.0f}"

        awards_data = raw.get("prestigiousAwardSummary") or {}
        awards = "N/A"
        wins = awards_data.get("wins", 0)
        noms = awards_data.get("nominations", 0)
        if wins or noms:
            parts = []
            if wins:
                parts.append(f"{wins} win{'s' if wins != 1 else ''}")
            if noms:
                parts.append(f"{noms} nomination{'s' if noms != 1 else ''}")
            awards = " & ".join(parts)

        seasons = (raw.get("episodes") or {}).get("seasons") or []
        if seasons:
            len(seasons)

        trailer_url = (raw.get("trailer") or {}).get("embedUrl") or None

        return {
            "Title": (raw.get("titleText") or {}).get("text", "N/A"),
            "Year": year_str,
            "Rated": (raw.get("certificate") or {}).get("rating", "N/A"),
            "Released": released,
            "Runtime": runtime,
            "Genre": _join_list(raw, "genres", "text"),
            "Director": _join_credits("directors"),
            "Writer": _join_credits("writers"),
            "Actors": _join_credits("cast"),
            "Plot": ((raw.get("plot") or {}).get("plotText") or {}).get(
                "plainText", "N/A"
            ),
            "Language": _join_list(raw, "spokenLanguages", "text"),
            "Country": _join_list(raw, "countriesOfOrigin", "text"),
            "Awards": awards,
            "Poster": poster_url,
            "Trailer": trailer_url,
            "Ratings": ratings,
            "Metascore": str(metascore) if metascore else "N/A",
            "imdbRating": str(imdb_rating) if imdb_rating else "N/A",
            "imdbVotes": str(imdb_votes) if imdb_votes else "N/A",
            "imdbID": imdb_id,
            "Type": omdb_type,
            "DVD": "N/A",
            "BoxOffice": box_office,
            "Production": "N/A",
            "Website": "N/A",
            "Response": "True",
        }
