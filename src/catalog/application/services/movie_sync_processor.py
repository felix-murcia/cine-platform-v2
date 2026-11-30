"""Colaborador de aplicación: sincronización de películas individuales.

Extraído de SyncCatalogUseCase para reducir responsabilidades sin alterar
comportamiento observable, contratos ni compatibilidad.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
from collections.abc import Callable
from typing import TYPE_CHECKING

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader, IMovieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.kernel.files import IFileSystem

if TYPE_CHECKING:
    from src.catalog.application.use_cases.sync_catalog import SyncResult

logger = logging.getLogger(__name__)


class MovieSyncProcessor:
    """Procesa la sincronización de una película individual."""

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        metadata_provider: IMetadataProvider,
        poster_service: IPosterService,
        filename_parser: MediaFilenameParser,
        extract_category_from_path: Callable[[str], str | None],
        is_integrity_conflict: Callable[[BaseException], bool],
        safe_rollback: Callable[[], None],
        poster_delay_seconds: float = 1.0,
        *,
        files: IFileSystem,
    ) -> None:
        self._files = files
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._metadata = metadata_provider
        self._poster = poster_service
        self._parser = filename_parser
        self._extract_category_from_path = extract_category_from_path
        self._is_integrity_conflict = is_integrity_conflict
        self._safe_rollback = safe_rollback
        self._poster_delay_seconds = poster_delay_seconds

    async def sync_single_movie(self, file_path: str, result: SyncResult) -> None:
        """Sincroniza una sola película desde el filesystem."""
        filename = os.path.basename(file_path)
        movie_name = self._parser.parse_movie(filename)

        # El filename es la clave de identidad.
        existing = self.find_existing_movie_by_filename(filename)
        if existing:
            await self._refresh_movie(existing, file_path, result)
            return
        if self._matches_by_title(movie_name, file_path, result):
            return

        metadata = await self._fetch_movie_metadata(movie_name, filename, result)
        poster = await self._poster_data_url(metadata, filename)
        # Rate limiting entre descargas de póster para evitar baneo de IMDb.
        await asyncio.sleep(self._poster_delay_seconds)
        self._store(self._build_movie(file_path, movie_name, metadata, poster), result)

    async def _refresh_movie(
        self, existing: Movie, file_path: str, result: SyncResult
    ) -> None:
        """Reubica la película o completa sus metadatos desde IMDb."""
        if self._relocate(existing, file_path, result):
            return
        filename = os.path.basename(file_path)
        needs_plot = existing.imdb_id and existing.plot is None
        if needs_plot and await self.try_enrich_existing_movie(existing, result):
            result.updated += 1
            logger.info("Película '%s' re-enriquecida desde IMDb (backfill)", filename)
            return
        result.skipped += 1
        logger.info("Película '%s' ya existe en BD, omitiendo", filename)

    def _matches_by_title(self, movie_name, file_path: str, result: SyncResult) -> bool:
        """Cubre el cambio de nombre de un archivo ya catalogado."""
        same_title = self._movie_reader.find_by_title_and_year(
            movie_name.title, movie_name.year
        )
        if not same_title:
            return False
        if not any(self._relocate(m, file_path, result) for m in same_title):
            logger.info(
                "Película '%s' encontrada en BD por título, omitiendo",
                os.path.basename(file_path),
            )
            result.skipped += 1
        return True

    async def _fetch_movie_metadata(
        self, movie_name, filename: str, result: SyncResult
    ) -> dict | None:
        try:
            metadata = await self._metadata.fetch_metadata(
                title=movie_name.title,
                year=movie_name.year,
                media_type="movie",
            )
        except Exception:
            logger.exception(
                "Error obteniendo metadatos IMDB para '%s'",
                filename,
            )
            metadata = None

        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning(
                "encontrado IMDB no encontró '%s', se insertará como local", filename
            )
        return metadata

    async def _poster_data_url(
        self, metadata: dict | None, filename: str
    ) -> str | None:
        """Descarga el póster de IMDb y lo devuelve como data URL AVIF."""
        url = metadata.get("Poster") if metadata else None
        if not url or url == "N/A":
            return None
        try:
            avif = await self._poster.download_and_convert_to_avif(url)
            if not avif:
                logger.warning("No se pudo convertir poster a AVIF para '%s'", filename)
                return None
            encoded = base64.b64encode(avif).decode("ascii")
            logger.info("Poster AVIF creado para '%s' (%d bytes)", filename, len(avif))
            return f"data:image/avif;base64,{encoded}"
        except Exception:
            logger.exception(
                "Error convirtiendo poster a AVIF para '%s'",
                filename,
            )
            return None

    def _build_movie(
        self, file_path: str, movie_name, metadata: dict | None, poster: str | None
    ) -> Movie:
        metadata = ImdbMetadataMapper.without_placeholders(metadata)
        data = metadata or {}
        runtime = data.get("Runtime")
        minutes = (
            int(runtime.split()[0])
            if runtime is not None and runtime != "N/A"
            else None
        )
        rating = data.get("imdbRating")
        # Sin género de IMDb se usa la carpeta padre, como organiza el legacy.
        genre = metadata["Genre"] if metadata else None
        category = self._extract_category_from_path(file_path)
        return Movie(
            title=movie_name.title,
            year=movie_name.year,
            path=file_path,
            filename=os.path.basename(file_path),
            thumbnail=metadata["Poster"] if metadata else None,
            duration=minutes,
            size=self._files.size(file_path) if self._files.exists(file_path) else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            genre=genre or category,
            director=metadata["Director"] if metadata else None,
            actors=metadata["Actors"] if metadata else None,
            poster=poster,
            imdb_rating=float(rating)
            if rating is not None and rating != "N/A"
            else None,
            runtime=minutes,
            language=metadata["Language"] if metadata else None,
            country=metadata["Country"] if metadata else None,
            awards=metadata["Awards"] if metadata else None,
            box_office=metadata["BoxOffice"] if metadata else None,
            production=metadata["Production"] if metadata else None,
            codec=None,
            resolution=None,
            is_optimized=movie_name.is_optimized,
            optimized_profile=None,
            metadata_source="imdb" if metadata else "local",
            trailer_url=data.get("Trailer"),
        )

    def _store(self, movie: Movie, result: SyncResult) -> None:
        if movie.imdb_id:
            existing = self._movie_reader.get_by_imdb_id(movie.imdb_id)
            if existing is not None:
                self._store_over(existing, movie, result)
                return

        try:
            self._movie_writer.save(movie)
        except Exception as e:
            if not self._is_integrity_conflict(e):
                raise
            # El rollback se delega al límite transaccional correspondiente.
            error_msg = str(getattr(e, "orig", e))
            logger.warning(
                "Conflicto de integridad sincronizando '%s': %s",
                movie.filename,
                error_msg,
            )
            self._safe_rollback()
            result.skipped += 1
            result.errors.append({"file": movie.path, "error": error_msg})
            return

        result.created += 1
        logger.info(
            "Película '%s' creada con metadata_source=%s",
            movie.filename,
            movie.metadata_source,
        )

    def _store_over(self, existing: Movie, movie: Movie, result: SyncResult) -> None:
        """imdb_id es único: el registro solo cambia de archivo si perdió el suyo."""
        if existing.path and self._files.exists(existing.path):
            error_msg = f"imdb_id {movie.imdb_id} ya asignado a '{existing.path}'"
            logger.warning("Duplicado sin importar '%s': %s", movie.path, error_msg)
            result.skipped += 1
            result.errors.append({"file": movie.path, "error": error_msg})
            return
        ImdbMetadataMapper.copy_movie_fields(existing, movie)
        self._movie_writer.update(existing)
        result.updated += 1
        logger.info(
            "Película '%s' actualizada (imdb_id ya existía): %s",
            movie.filename,
            movie.imdb_id,
        )

    async def try_enrich_existing_movie(self, movie: Movie, result: SyncResult) -> bool:
        """Intenta enriquecer una película existente desde IMDb por imdb_id.

        Se activa cuando falta al menos un campo clave (plot, género, director,
        actores, calificación o duración). Aplica todos los campos que IMDb
        provea sin sobrescribir los que ya tiene la BD. Solo se marca
        metadata_source="imdb" cuando realmente se obtuvo la sinopsis.
        """
        if not ImdbMetadataMapper.needs_backfill_movie(movie):
            return False

        try:
            metadata = await self._metadata.fetch_metadata(
                title=movie.title,
                imdb_id=movie.imdb_id,
                media_type="movie",
            )
        except Exception:
            logger.exception(
                "Error obteniendo metadatos IMDB para '%s'",
                movie.title,
            )
            return False

        if metadata is None:
            result.imdb_failures += 1
            return False

        changed = ImdbMetadataMapper.apply_imdb_movie(movie, metadata)

        if movie.plot is not None:
            movie.metadata_source = "imdb"
            changed = True

        if changed:
            self._movie_writer.update(movie)
            result.imdb_success += 1
            logger.info(
                "Película '%s' re-enriquecida desde IMDb (backfill)", movie.title
            )
            return True

        result.imdb_failures += 1
        return False

    def _relocate(self, movie: Movie, file_path: str, result: SyncResult) -> bool:
        """Archivo movido o renombrado: la fila conserva su id y sus datos.

        Sin esto la limpieza de huérfanos borraría la película y, con ella,
        el progreso, los favoritos y los comentarios.
        """
        if movie.path == file_path or self._files.exists(movie.path):
            return False
        logger.info("Película movida: '%s' -> '%s'", movie.path, file_path)
        movie.path = file_path
        movie.filename = os.path.basename(file_path)
        movie.is_optimized = self._parser.parse_movie(movie.filename).is_optimized
        self._movie_writer.update(movie)
        result.updated += 1
        return True

    def find_existing_movie_by_filename(self, filename: str) -> Movie | None:
        """Busca película existente por nombre de archivo (clave de identidad)."""
        return self._movie_reader.find_by_filename(filename)
