"""Colaborador de aplicación: agrupamiento y descubrimiento de episodios.

Extraído de SyncCatalogUseCase para separar la lógica de agrupamiento de archivos
de episodios por serie y el parseo de metadatos de episodios.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

if TYPE_CHECKING:
    from src.catalog.domain.models import Episode


class EpisodeFileGrouper:
    """Agrupa archivos de episodios por serie y descubre entidades Episode."""

    def __init__(self, filename_parser: MediaFilenameParser) -> None:
        self._parser = filename_parser

    def group_episode_files_by_serie(
        self, serie_files: list[str]
    ) -> dict[str, list[str]]:
        """Agrupa archivos de episodio por nombre de serie (carpeta raíz de la serie)."""
        import os

        groups: dict[str, list[str]] = {}
        for file_path in serie_files:
            # Estructura esperada: /series/<SerieName>/<Season>/<EpisodeFile>
            serie_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))
            groups.setdefault(serie_name, []).append(file_path)
        return groups

    def discover_episodes(self, episode_files: list[str]) -> list[Episode]:
        """Parsea archivos de episodio y devuelve entidades Episode ordenadas."""
        from src.catalog.domain.models import Episode

        episodes: list[Episode] = []
        for file_path in episode_files:
            parsed = self._parser.parse_episode(file_path)
            episode = Episode(
                season=parsed.season,
                episode=parsed.episode,
                title=parsed.title,
                filename=parsed.filename,
                path=file_path,
            )
            episodes.append(episode)
        # Ordenar por temporada y episodio
        episodes.sort(key=lambda e: (e.season or 0, e.episode or 0))
        return episodes
