"""Colaborador de aplicación: sincronización de series y agrupación de episodios.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable
from typing import TYPE_CHECKING

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Episode, PosterImage, Serie
from src.catalog.domain.ports.out.repositories import ISerieReader, ISerieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

if TYPE_CHECKING:
    from src.catalog.application.use_cases.sync_catalog import SyncResult

from src.shared.kernel.files import IFileSystem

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
        safe_rollback: Callable[[], None],
        request_delay_seconds: float = 0,
        *,
        files: IFileSystem,
        poster_service: IPosterService,
    ) -> None:
        self._files = files
        self._poster = poster_service
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider
        self._parser = filename_parser
        self._extract_category_from_path = extract_category_from_path
        self._is_integrity_conflict = is_integrity_conflict
        self._safe_rollback = safe_rollback
        self._request_delay_seconds = request_delay_seconds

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
        self, serie_name: str, episode_files: list[str], result: SyncResult
    ) -> None:
        """Sincroniza una serie y sus episodios desde el filesystem."""
        episodes = self.discover_episodes(episode_files)

        existing = self.find_existing_serie_by_name(serie_name)
        if existing:
            await self._refresh_serie(existing, episodes, result)
            return

        metadata = await self._fetch_serie_metadata(serie_name, result)
        new_serie = self._build_serie(serie_name, episode_files, episodes, metadata)
        saved = self._save_new_serie(new_serie, result)
        if saved:
            await self._store_poster(saved, new_serie.poster)

    async def _refresh_serie(
        self,
        existing: Serie,
        episodes: list[Episode],
        result: SyncResult,
    ) -> None:
        """Completa metadatos y episodios de una serie ya registrada."""
        if existing.imdb_id and self._needs_backfill_serie(existing):
            await self.try_enrich_existing_serie(existing, result)
        try:
            self._add_missing_episodes(existing, episodes, result)
        except Exception as e:
            logger.warning(
                "No se pudieron poblar episodios para serie '%s': %s",
                existing.name,
                e,
                exc_info=True,
            )

    def _add_missing_episodes(
        self,
        existing: Serie,
        episodes: list[Episode],
        result: SyncResult,
    ) -> None:
        """Reubica los movidos y añade los no registrados."""
        moved = self._relocate_moved_episodes(existing, episodes)
        filenames = {e.filename for e in existing.episodes}
        numbers = {(e.season, e.episode_number) for e in existing.episodes}
        new = [
            e
            for e in episodes
            if e.filename not in filenames
            and (e.season, e.episode_number) not in numbers
        ]
        if not new and not moved:
            return
        existing.episodes = [*existing.episodes, *new]
        existing.total_seasons = max(e.season for e in existing.episodes)
        self._serie_writer.update(existing)
        result.updated += 1
        logger.info(
            "Serie '%s': %d episodios añadidos, %d reubicados",
            existing.name,
            len(new),
            moved,
        )

    def _relocate_moved_episodes(self, existing: Serie, episodes: list[Episode]) -> int:
        """Un archivo renombrado conserva su episodio: se actualiza la ruta."""
        found = {(e.season, e.episode_number): e for e in episodes}
        moved = 0
        for episode in existing.episodes:
            candidate = found.get((episode.season, episode.episode_number))
            if candidate is None or candidate.path == episode.path:
                continue
            if self._files.exists(episode.path):
                continue
            episode.path, episode.filename = candidate.path, candidate.filename
            moved += 1
        return moved

    async def _fetch_serie_metadata(
        self, serie_name: str, result: SyncResult
    ) -> dict | None:
        # Rate limiting: el mismo ritmo que las películas para evitar baneos.
        await asyncio.sleep(self._request_delay_seconds)
        try:
            metadata = await self._metadata.fetch_metadata(
                title=serie_name, media_type="serie"
            )
        except Exception:
            logger.exception(
                "Error obteniendo metadatos IMDB para serie '%s'",
                serie_name,
            )
            metadata = None

        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning("IMDb no encontró '%s', se insertará como local", serie_name)
        return metadata

    def _build_serie(
        self,
        serie_name: str,
        episode_files: list[str],
        episodes: list[Episode],
        metadata: dict | None,
    ) -> Serie:
        metadata = ImdbMetadataMapper.without_placeholders(metadata)
        data = metadata or {}
        rating = data.get("imdbRating")
        year_start, year_end = ImdbMetadataMapper.parse_year_range(data.get("Year"))
        return Serie(
            name=serie_name,
            year_start=year_start,
            year_end=year_end,
            path=os.path.dirname(os.path.dirname(episode_files[0]))
            if episode_files
            else "",
            thumbnail=metadata["Poster"] if metadata else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            genre=data.get("Genre"),
            creator=None,
            actors=metadata["Actors"] if metadata else None,
            poster=metadata["Poster"] if metadata else None,
            imdb_rating=float(rating)
            if rating is not None and rating != "N/A"
            else None,
            total_seasons=max((ep.season for ep in episodes), default=None),
            trailer_url=data.get("Trailer"),
            episodes=episodes,
            metadata_source="imdb" if metadata else "local",
        )

    async def _store_poster(self, serie: Serie, url: str | None) -> None:
        """Guarda la imagen en la BD; un fallo no deshace la serie creada."""
        if not url:
            return
        try:
            avif = await self._poster.download_and_convert_to_avif(url)
            if not avif:
                logger.warning("No se pudo convertir el póster de '%s'", serie.name)
                return
            self._serie_writer.save_poster(
                str(serie.id), PosterImage(avif, "image/avif")
            )
        except Exception:
            logger.exception("Error guardando el póster de '%s'", serie.name)
            self._safe_rollback()

    def _save_new_serie(self, serie: Serie, result: SyncResult) -> Serie | None:
        try:
            saved = self._serie_writer.save(serie)
            result.created += 1
            logger.info(
                "Serie '%s' creada con %d episodios (%d temporadas), metadata_source=%s",
                serie.name,
                len(serie.episodes),
                serie.total_seasons or 0,
                serie.metadata_source,
            )
            return saved
        except Exception as e:
            if not self._is_integrity_conflict(e):
                raise
            self._resolve_serie_conflict(serie, str(getattr(e, "orig", e)), result)
            return None

    def _resolve_serie_conflict(
        self, serie: Serie, error_msg: str, result: SyncResult
    ) -> None:
        """Violación de constraint: aprovecha los episodios en la ya existente."""
        logger.warning(
            "Conflicto de integridad sincronizando serie '%s': %s",
            serie.name,
            error_msg,
        )
        self._safe_rollback()
        existing = self.find_existing_serie_by_name(serie.name)
        if existing:
            try:
                self._add_missing_episodes(existing, serie.episodes, result)
            except Exception:
                logger.warning(
                    "No se pudo actualizar serie existente '%s' tras conflicto de sincronización",
                    serie.name,
                    exc_info=True,
                )
        result.skipped += 1
        result.errors.append({"file": serie.name, "error": error_msg})

    async def try_enrich_existing_serie(self, serie: Serie, result: SyncResult) -> bool:
        """Intenta enriquecer una serie existente desde IMDb por imdb_id.

        Se activa cuando falta al menos un campo clave (plot, género, creador,
        actores o calificación). Aplica todos los campos que IMDb provea sin
        sobrescribir los que ya tiene la BD.
        """
        if not self._needs_backfill_serie(serie):
            return False

        await asyncio.sleep(self._request_delay_seconds)
        try:
            metadata = await self._metadata.fetch_metadata(
                title=serie.name,
                imdb_id=serie.imdb_id,
                media_type="serie",
            )
        except Exception:
            logger.exception(
                "Error obteniendo metadatos IMDB para serie '%s'",
                serie.name,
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
        return self._serie_reader.find_by_name(name)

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
