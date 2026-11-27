"""Adaptador de salida OMDB - cliente HTTP contra la API de OMDB."""

import logging

import httpx

from src.catalog.domain.ports.out.services import IMetadataProvider
from src.shared.config import OMDB_API_KEY, OMDB_LANGUAGE

logger = logging.getLogger(__name__)

BASE_URL = "http://www.omdbapi.com/"


class OMDBMetadataAdapter(IMetadataProvider):
    """Cliente HTTP sincronico contra la API de OMDB para metadatos de peliculas."""

    def __init__(self, api_key: str | None = None, language: str | None = None):
        self._api_key = api_key
        self._language = language if language is not None else OMDB_LANGUAGE
        self._session = httpx.Client(timeout=10)

    # --- IMetadataProvider -------------------------------------------------

    def fetch_metadata(
        self,
        title: str,
        imdb_id: str | None = None,
        media_type: str | None = None,
    ) -> dict | None:
        if not self._api_key:
            return None

        key = self._api_key or OMDB_API_KEY
        if not key:
            return None

        try:
            if imdb_id:
                params = {
                    "i": imdb_id,
                    "apikey": key,
                    "plot": "full",
                    "r": "json",
                    "lang": self._language,
                }
            else:
                params = {
                    "t": title,
                    "type": "movie",
                    "plot": "full",
                    "r": "json",
                    "lang": self._language,
                    "apikey": key,
                }

            resp = self._session.get(BASE_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

            if data.get("Response") == "False":
                return None

            return data
        except Exception as exc:
            # Sin traza ni mensaje: incluyen la URL con la apikey.
            logger.warning("OMDB falló para %r: %s", title, type(exc).__name__)
            return None

    def is_available(self) -> bool:
        return bool(self._api_key)
