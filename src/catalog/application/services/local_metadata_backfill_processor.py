"""Colaborador de aplicación: backfill de metadatos locales.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider

# Rate limiting: 1 segundo entre consultas a IMDb para evitar baneo
# (mismo valor que _POSTER_DOWNLOAD_DELAY_SECONDS en sync_catalog.py)
_POSTER_DOWNLOAD_DELAY_SECONDS = 1.0

logger = logging.getLogger(__name__)


class LocalMetadataBackfillProcessor:
    """Procesa el backfill de metadatos locales para películas y series."""

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        serie_reader: ISerieReader,
        serie_writer: ISerieWriter,
        metadata_provider: IMetadataProvider,
        is_integrity_conflict: Callable[[BaseException], bool],
        safe_rollback: Callable[[Any], None],
    ) -> None:
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider
        self._is_integrity_conflict = is_integrity_conflict
        self._safe_rollback = safe_rollback

    async def backfill_local_metadata(self, result: Any) -> None:
        """Backfill de metadatos desde IMDb para registros locales existentes.

        Recorre todas las películas y series con metadata_source='local',
        consulta IMDb por título+año y, si hay resultados,
        actualiza los campos y cambia metadata_source a 'imdb'. Si IMDb no
        devuelve resultados o falla la API, se mantiene como 'local' y se
        registra un WARNING para no perder el registro ni romper el proceso.

        Se ejecuta al principio de execute() para sanear lo que ya existe en
        BD antes de procesar los archivos nuevos del filesystem.
        """
        # --- Películas ---
        for movie in self._movie_reader.list_all():
            if movie.metadata_source != "local":
                continue
            try:
                metadata = await self._metadata.fetch_metadata(
                    title=movie.title,
                    year=movie.year,
                    media_type="movie",
                )
            except Exception as e:
                logger.warning(
                    "IMDb error para película local '%s': %s", movie.title, e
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
            self._apply_imdb_movie(movie, metadata)
            movie.update_metadata_source("imdb")
            self._movie_writer.update(movie)
            result.imdb_success += 1
            logger.info(
                "Película local '%s' actualizada desde IMDb (metadata_source=imdb)",
                movie.title,
            )
            # Rate limiting: 1s entre consultas a IMDb para evitar baneo.
            await asyncio.sleep(_POSTER_DOWNLOAD_DELAY_SECONDS)

        # --- Series ---
        for serie in self._serie_reader.list_all():
            if getattr(serie, "metadata_source", "local") != "local":
                continue
            try:
                metadata = await self._metadata.fetch_metadata(
                    title=serie.name,
                    year=getattr(serie, "year_start", None),
                    media_type="serie",
                )
            except Exception as e:
                logger.warning("IMDb error para serie local '%s': %s", serie.name, e)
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
            self._apply_imdb_serie(serie, metadata)
            serie.update_metadata_source("imdb")
            self._serie_writer.update(serie)
            result.imdb_success += 1
            logger.info(
                "Serie local '%s' actualizada desde IMDb (metadata_source=imdb)",
                serie.name,
            )
            # Rate limiting: 1s entre consultas a IMDb para evitar baneo.
            await asyncio.sleep(_POSTER_DOWNLOAD_DELAY_SECONDS)

    @staticmethod
    def _apply_imdb_movie(movie: Movie, metadata: dict[str, Any]) -> bool:
        """Aplica los campos de texto de IMDb a una película existente."""
        return ImdbMetadataMapper.apply_imdb_movie(movie, metadata)

    @staticmethod
    def _apply_imdb_serie(serie: Serie, metadata: dict[str, Any]) -> bool:
        """Aplica los campos de texto de IMDb a una serie existente."""
        return ImdbMetadataMapper.apply_imdb_serie(serie, metadata)
