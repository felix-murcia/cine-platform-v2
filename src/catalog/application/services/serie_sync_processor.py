"""Colaborador de aplicación: sincronización de series y agrupación de episodios.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from typing import Any

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Episode, Serie
from src.catalog.domain.ports.out.repositories import ISerieReader, ISerieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

logger = logging.getLogger(__name__)


class SerieSyncProcessor:
    """Procesa la sincronización de series y agrupación de episodios."""

    def __init__(
        self,
        serie_reader: ISerieReader,
        serie_writer: ISerieWriter,
        metadata_provider: IMetadataProvider,
        filename_parser: MediaFilenameParser,
        extract_category_from_path: Callable[[str], str | None],
        is_integrity_conflict: Callable[[BaseException], bool],
        safe_rollback: Callable[[Any], None],
    ) -> None:
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider
        self._parser = filename_parser
        self._extract_category_from_path = extract_category_from_path
        self._is_integrity_conflict = is_integrity_conflict
        self._safe_rollback = safe_rollback

    @staticmethod
    def group_episode_files_by_serie(serie_files: list[str]) -> dict:
        """Agrupa archivos de episodio por nombre de serie (carpeta raíz de la serie)."""
        groups: dict = {}
        for file_path in serie_files:
            serie_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))
            groups.setdefault(serie_name, []).append(file_path)
        return groups

    def discover_episodes(self, episode_files: list[str]) -> list[Episode]:
        """Parse archivos de episodio y devuelve entidades Episode ordenadas."""
        episodes: list[Episode] = []
        for file_path in episode_files:
            ep_meta = self._parser.parse_episode(os.path.basename(file_path))
            if ep_meta is None:
                continue
            episodes.append(
                Episode(
                    season=ep_meta.season,
                    episode_number=ep_meta.episode,
                    title=ep_meta.serie_title,
                    path=file_path,
                    filename=os.path.basename(file_path),
                )
            )
        episodes.sort(key=lambda e: (e.season, e.episode_number))
        return episodes

    async def sync_single_serie(
        self, serie_name: str, episode_files: list[str], result: Any
    ) -> None:
        """Sincroniza una serie y sus episodios desde el filesystem."""
        # 1. Descubrir episodios del filesystem
        episodes = self.discover_episodes(episode_files)
        total_seasons = (
            max((ep.season for ep in episodes), default=None) if episodes else None
        )

        # 2. Verificar si ya existe en la base de datos por nombre de serie
        existing = self.find_existing_serie_by_name(serie_name)
        if existing:
            # Backfill de metadatos si falta algo
            if existing.imdb_id and self._needs_backfill_serie(existing):
                await self.try_enrich_existing_serie(existing, result)
            # (Re)poblar episodios cuando faltan en BD
            try:
                if not existing.episodes and episodes:
                    existing.episodes = episodes
                    existing.total_seasons = total_seasons
                    self._serie_writer.update(existing)
                    result.updated += 1
                    logger.info(
                        "Serie '%s' poblada con %d episodios (%d temporadas)",
                        serie_name,
                        len(episodes),
                        total_seasons or 0,
                    )
            except Exception as e:
                logger.warning(
                    "No se pudieron poblar episodios para serie '%s': %s",
                    serie_name,
                    e,
                )
            return

        # 3. Buscar por título limpio en BD
        search_results = self._serie_reader.search(serie_name)
        if search_results:
            # Sólo omitimos si el nombre de serie coincide realmente con una serie en BD.
            # Si el título es similar pero la serie es diferente, es una serie nueva.
            name_matches = any(s.name == serie_name for s in search_results)
            if name_matches:
                logger.info(
                    "Serie '%s' encontrada en BD por título, omitiendo", serie_name
                )
                result.skipped += 1
                return

        # 4. Llamar a IMDB para obtener metadatos (async -> await)
        try:
            metadata = await self._metadata.fetch_metadata(
                title=serie_name, media_type="serie"
            )
        except Exception as e:
            logger.error(
                "Error obteniendo metadatos IMDB para serie '%s': %s", serie_name, e
            )
            metadata = None

        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning("IMDb no encontró '%s', se insertará como local", serie_name)

        # 5. Crear serie con episodios y metadata_source apropiado
        metadata_source = "imdb" if metadata else "local"
        serie_path = (
            os.path.dirname(os.path.dirname(episode_files[0])) if episode_files else ""
        )

        new_serie = Serie(
            name=serie_name,
            year_start=int(metadata["Year"])
            if metadata and metadata.get("Year")
            else None,
            year_end=None,
            path=serie_path,
            thumbnail=metadata["Poster"] if metadata else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            creator=None,
            actors=metadata["Actors"] if metadata else None,
            poster=metadata["Poster"] if metadata else None,
            imdb_rating=float(metadata["imdbRating"])
            if metadata and metadata.get("imdbRating") not in (None, "N/A")
            else None,
            total_seasons=total_seasons,
            trailer_url=metadata.get("Trailer") if metadata else None,
            episodes=episodes,
            # NOTE: metadata_source computado pero no pasado a constructor (bug preservado)
        )

        try:
            self._serie_writer.save(new_serie)
            result.created += 1
            logger.info(
                "Serie '%s' creada con %d episodios (%d temporadas), metadata_source=%s",
                serie_name,
                len(episodes),
                total_seasons or 0,
                metadata_source,
            )
        except Exception as e:
            if not self._is_integrity_conflict(e):
                raise
            # Cualquier violación de constraint (UNIQUE path/name, NOT NULL) → log WARNING.
            error_msg = str(getattr(e, "orig", e))
            logger.warning(
                "Conflicto de integridad sincronizando serie '%s': %s",
                serie_name,
                error_msg,
            )
            self._safe_rollback(self._serie_writer)
            existing = self.find_existing_serie_by_name(serie_name)
            if existing:
                # Actualizar episodios si faltan
                try:
                    if not existing.episodes and episodes:
                        existing.episodes = episodes
                        existing.total_seasons = total_seasons
                        self._serie_writer.update(existing)
                        result.updated += 1
                except Exception:
                    logger.warning(
                        "No se pudo actualizar serie existente '%s' tras conflicto de sincronización",
                        serie_name,
                        exc_info=True,
                    )
            result.skipped += 1
            result.errors.append({"file": serie_name, "error": error_msg})

    async def try_enrich_existing_serie(self, serie: Serie, result: Any) -> bool:
        """Intenta enriquecer una serie existente desde IMDb por imdb_id.

        Se activa cuando falta al menos un campo clave (plot, género, creador,
        actores o calificación). Aplica todos los campos que IMDb provea sin
        sobrescribir los que ya tiene la BD.
        """
        if not self._needs_backfill_serie(serie):
            return False

        try:
            metadata = await self._metadata.fetch_metadata(
                title=serie.name,
                imdb_id=serie.imdb_id,
                media_type="serie",
            )
        except Exception as e:
            logger.error(
                "Error obteniendo metadatos IMDB para serie '%s': %s", serie.name, e
            )
            return False

        if metadata is None:
            result.imdb_failures += 1
            return False

        changed = self._apply_imdb_serie(serie, metadata)

        if changed:
            self._serie_writer.update(serie)
            result.imdb_success += 1
            logger.info("Serie '%s' re-enriquecida desde IMDb (backfill)", serie.name)
            return True

        result.imdb_failures += 1
        return False

    def find_existing_serie_by_name(self, name: str) -> Serie | None:
        """Busca serie existente por nombre (clave de identidad)."""
        results = self._serie_reader.search(name)
        for s in results:
            if s.name == name:
                return s
        return None

    # Wrappers estáticos delegados a ImdbMetadataMapper (compatibilidad)
    @staticmethod
    def _needs_backfill_serie(serie: Serie) -> bool:
        """True si la serie le falta al menos un campo clave de IMDb."""
        return ImdbMetadataMapper.needs_backfill_serie(serie)

    @staticmethod
    def _apply_fields(obj, mapping: dict) -> bool:
        """Aplica pares campo->valor a un objeto sin sobrescribir lo ya lleno."""
        return ImdbMetadataMapper.apply_fields(obj, mapping)

    @staticmethod
    def _apply_imdb_serie(serie: Serie, metadata: dict) -> bool:
        """Aplica los campos de texto de IMDb a una serie existente."""
        return ImdbMetadataMapper.apply_imdb_serie(serie, metadata)
