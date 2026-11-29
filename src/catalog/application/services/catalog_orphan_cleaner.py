"""Colaborador de aplicación: limpieza de huérfanos del catálogo.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

from src.catalog.application.services.catalog_file_scanner import CatalogFileScanner
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.shared.kernel.files import IFileSystem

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
        movies_folder: str | None = None,
        series_folder: str | None = None,
        *,
        files: IFileSystem,
    ) -> None:
        self._files = files
        self._movies_folder = movies_folder
        self._series_folder = series_folder
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer

    async def remove_orphan_movies(self, result: SyncResult) -> None:
        """Elimina de BD las películas cuyo archivo ya no existe en el filesystem."""
        all_movies = self._movie_reader.list_file_refs()
        for movie in all_movies:
            if (
                movie.path  # Sin archivo no hay nada que pueda desaparecer.
                and not self._files.exists(movie.path)
                and self._can_delete(movie.path, self._movies_folder)
            ):
                self._movie_writer.delete(movie.id)
                result.deleted += 1
                logger.info(
                    "Película huérfana eliminada de BD: '%s' (archivo desaparecido: %s)",
                    movie.title,
                    movie.path,
                )

    async def remove_orphan_series(self, result: SyncResult) -> None:
        """Elimina de BD las series cuyo directorio ya no existe en el filesystem."""
        all_series = self._serie_reader.list_file_refs()
        for serie in all_series:
            if (
                serie.path  # Sin archivo no hay nada que pueda desaparecer.
                and not self._files.exists(serie.path)
                and self._can_delete(serie.path, self._series_folder)
            ):
                self._serie_writer.delete(serie.id)
                result.deleted += 1
                logger.info(
                    "Serie huérfana eliminada de BD: '%s' (directorio desaparecido: %s)",
                    serie.title,
                    serie.path,
                )

    async def remove_missing_episodes(self, result: SyncResult) -> None:
        """Retira los episodios cuyo archivo ya no existe en series presentes."""
        for serie in self._serie_reader.list_all():
            if not self._files.exists(serie.path):
                continue
            missing = [
                e
                for e in serie.episodes
                if not self._files.exists(e.path)
                and self._can_delete(e.path, self._series_folder)
            ]
            if not missing:
                continue
            serie.episodes = [e for e in serie.episodes if e not in missing]
            self._serie_writer.update(serie)
            result.updated += 1
            for episode in missing:
                logger.info(
                    "Episodio retirado de '%s' (archivo desaparecido: %s)",
                    serie.name,
                    episode.path,
                )

    def _can_delete(self, path: str, root: str | None) -> bool:
        """Exige que la carpeta de primer nivel de la ruta esté montada.

        Una carpeta ausente o sin vídeos puede ser un disco sin montar. Sin
        raíz configurada no hay barrido y, por tanto, nada que proteger.
        """
        if not root:
            return True
        root = os.path.expanduser(root)
        top_level = os.path.relpath(path, root).split(os.sep)[0]
        if top_level != os.pardir and any(
            CatalogFileScanner.is_video_file(name)
            for _, _, names in self._files.walk(os.path.join(root, top_level))
            for name in names
        ):
            return True
        logger.warning(
            "Huérfano conservado: no se puede verificar su carpeta (%s)", path
        )
        return False
