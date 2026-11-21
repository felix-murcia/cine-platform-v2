"""Colaborador de aplicación: limpieza de huérfanos del catálogo.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)

if TYPE_CHECKING:
    from src.catalog.application.use_cases.sync_catalog import SyncResult

logger = logging.getLogger(__name__)


class CatalogOrphanCleaner:
    """Detecta y elimina películas y series huérfanas del catálogo."""

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        serie_reader: ISerieReader,
        serie_writer: ISerieWriter,
    ) -> None:
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer

    async def remove_orphan_movies(self, result: SyncResult) -> None:
        """Elimina de BD las películas cuyo archivo ya no existe en el filesystem."""
        all_movies = self._movie_reader.list_all()
        for movie in all_movies:
            if not os.path.exists(movie.path):
                self._movie_writer.delete(movie.id)
                result.deleted += 1
                logger.info(
                    "Película huérfana eliminada de BD: '%s' (archivo desaparecido: %s)",
                    movie.title,
                    movie.path,
                )

    async def remove_orphan_series(self, result: SyncResult) -> None:
        """Elimina de BD las series cuyo directorio ya no existe en el filesystem."""
        all_series = self._serie_reader.list_all()
        for serie in all_series:
            if not os.path.exists(serie.path):
                self._serie_writer.delete(serie.id)
                result.deleted += 1
                logger.info(
                    "Serie huérfana eliminada de BD: '%s' (directorio desaparecido: %s)",
                    serie.name,
                    serie.path,
                )
