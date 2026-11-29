"""Colaborador de aplicación: backfill de metadatos locales.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import asyncio
import base64
import logging
from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Movie, PosterImage, Serie
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService

if TYPE_CHECKING:
    from src.catalog.application.use_cases.sync_catalog import SyncResult

# Rate limiting: 1 segundo entre consultas a IMDb para evitar baneo
# (mismo valor que _POSTER_DOWNLOAD_DELAY_SECONDS en sync_catalog.py)
_POSTER_DOWNLOAD_DELAY_SECONDS = 1.0

logger = logging.getLogger(__name__)


def _persist_directly(
    operation: Callable[[], object], label: str, result: SyncResult
) -> bool:
    operation()
    return True


class LocalMetadataBackfillProcessor:
    """Procesa el backfill de metadatos locales para películas y series."""

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        serie_reader: ISerieReader,
        serie_writer: ISerieWriter,
        metadata_provider: IMetadataProvider,
        persist_item: Callable[[Callable[[], object], str, SyncResult], bool]
        | None = None,
        *,
        poster_service: IPosterService,
    ) -> None:
        self._poster = poster_service
        self._persist_item = persist_item or _persist_directly
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider

    async def backfill_local_metadata(self, result: SyncResult) -> None:
        """Backfill de metadatos desde IMDb para registros locales existentes.

        Recorre todas las películas y series con metadata_source='local',
        consulta IMDb por título+año y, si hay resultados,
        actualiza los campos y cambia metadata_source a 'imdb'. Si IMDb no
        devuelve resultados o falla la API, se mantiene como 'local' y se
        registra un WARNING para no perder el registro ni romper el proceso.

        Se ejecuta al principio de execute() para sanear lo que ya existe en
        BD antes de procesar los archivos nuevos del filesystem.
        """
        await self._backfill_movies(result)
        await self._backfill_series(result)

    async def _backfill_movies(self, result: SyncResult) -> None:
        for movie in self._movie_reader.list_by_metadata_source("local"):
            try:
                metadata = await self._metadata.fetch_metadata(
                    title=movie.title,
                    year=movie.year,
                    media_type="movie",
                )
            except Exception as e:
                logger.warning(
                    "IMDb error para película local '%s': %s",
                    movie.title,
                    e,
                    exc_info=True,
                )
                result.imdb_failures += 1
                continue
            if metadata is None:
                logger.warning(
                    "IMDb no encontró resultados para película local '%s'",
                    movie.title,
                )
                # No incrementar imdb_failures: "no encontrado" no es error,
                # solo metadata ausente. El backfill solo enriquece cuando hay
                # resultados reales; si IMDb no tiene la película, se deja como local.
                continue
            ImdbMetadataMapper.apply_imdb_movie(movie, metadata)
            movie.update_metadata_source("imdb")
            if not self._persist_item(
                partial(self._movie_writer.update, movie), movie.title, result
            ):
                continue
            await self._store_movie_poster(movie, result)
            result.imdb_success += 1
            logger.info(
                "Película local '%s' actualizada desde IMDb (metadata_source=imdb)",
                movie.title,
            )
            # Rate limiting: 1s entre consultas a IMDb para evitar baneo.
            await asyncio.sleep(_POSTER_DOWNLOAD_DELAY_SECONDS)

    async def _backfill_series(self, result: SyncResult) -> None:
        for serie in self._serie_reader.list_by_metadata_source("local"):
            try:
                metadata = await self._metadata.fetch_metadata(
                    title=serie.name,
                    year=getattr(serie, "year_start", None),
                    media_type="serie",
                )
            except Exception as e:
                logger.warning(
                    "IMDb error para serie local '%s': %s", serie.name, e, exc_info=True
                )
                result.imdb_failures += 1
                continue
            if metadata is None:
                logger.warning(
                    "IMDb no encontró resultados para serie local '%s'",
                    serie.name,
                )
                # No incrementar imdb_failures: "no encontrado" no es error,
                # solo metadata ausente. El backfill solo enriquece cuando hay
                # resultados reales; si IMDb no tiene la serie, se deja como local.
                continue
            ImdbMetadataMapper.apply_imdb_serie(serie, metadata)
            serie.update_metadata_source("imdb")
            if not self._persist_item(
                partial(self._serie_writer.update, serie), serie.name, result
            ):
                continue
            await self._store_serie_poster(serie, result)
            result.imdb_success += 1
            logger.info(
                "Serie local '%s' actualizada desde IMDb (metadata_source=imdb)",
                serie.name,
            )
            # Rate limiting: 1s entre consultas a IMDb para evitar baneo.
            await asyncio.sleep(_POSTER_DOWNLOAD_DELAY_SECONDS)

    async def _store_movie_poster(self, movie: Movie, result: SyncResult) -> None:
        """Se guarda tras la URL: la imagen embebida no reemplaza el origen."""
        url = movie.poster or ""
        if not url.startswith("http"):
            return
        avif = await self._download_poster(url, movie.title)
        if not avif:
            return
        encoded = base64.b64encode(avif).decode("ascii")
        movie.update_poster(f"data:image/avif;base64,{encoded}")
        self._persist_item(
            partial(self._movie_writer.update, movie), movie.title, result
        )

    async def _store_serie_poster(self, serie: Serie, result: SyncResult) -> None:
        url = serie.poster or ""
        if serie.has_poster or not url.startswith("http"):
            return
        avif = await self._download_poster(url, serie.name)
        if not avif:
            return
        self._persist_item(
            partial(
                self._serie_writer.save_poster,
                str(serie.id),
                PosterImage(avif, "image/avif"),
            ),
            serie.name,
            result,
        )

    async def _download_poster(self, url: str, label: str) -> bytes | None:
        try:
            avif = await self._poster.download_and_convert_to_avif(url)
        except Exception:
            logger.exception("Error descargando el póster de '%s'", label)
            return None
        if not avif:
            logger.warning("No se pudo convertir el póster de '%s'", label)
        return avif
