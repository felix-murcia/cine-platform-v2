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
from typing import Any

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader, IMovieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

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
        safe_rollback: Callable[[Any], None],
        poster_delay_seconds: float = 1.0,
    ) -> None:
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._metadata = metadata_provider
        self._poster = poster_service
        self._parser = filename_parser
        self._extract_category_from_path = extract_category_from_path
        self._is_integrity_conflict = is_integrity_conflict
        self._safe_rollback = safe_rollback
        self._poster_delay_seconds = poster_delay_seconds

    async def sync_single_movie(self, file_path: str, result: Any) -> None:
        """Sincroniza una sola película desde el filesystem."""
        filename = os.path.basename(file_path)
        movie_name = self._parser.parse_movie(filename)

        # 1. Verificar si ya existe en la base de datos por filename (clave de identidad)
        existing = self.find_existing_movie_by_filename(filename)
        if existing:
            if self._relocate(existing, file_path, result):
                return
            # Backfill: si ya existe pero le faltan metadatos (plot) y tiene imdb_id,
            # enriquecer desde IMDb y persistir, igual que lo hace el legacy en la
            # tabla de catálogo. Así el detalle lee siempre de la BD.
            if existing.imdb_id and existing.plot is None:
                enriched = await self.try_enrich_existing_movie(existing, result)
                if enriched:
                    result.updated += 1
                    logger.info(
                        "Película '%s' re-enriquecida desde IMDb (backfill)", filename
                    )
                else:
                    result.skipped += 1
                    logger.info("Película '%s' ya existe en BD, omitiendo", filename)
            else:
                logger.info("Película '%s' ya existe en BD, omitiendo", filename)
                result.skipped += 1
            return

        # 2. Buscar por título limpio en BD (por si cambió el nombre del archivo)
        same_title = self._find_by_title_and_year(movie_name.title, movie_name.year)
        if same_title:
            if any(self._relocate(m, file_path, result) for m in same_title):
                return
            logger.info(
                "Película '%s' encontrada en BD por título, omitiendo", filename
            )
            result.skipped += 1
            return

        # 3. Llamar a IMDB para obtener metadatos (async -> await)
        try:
            metadata = await self._metadata.fetch_metadata(
                title=movie_name.title,
                year=movie_name.year,
                media_type="movie",
            )
        except Exception as e:
            logger.error("Error obteniendo metadatos IMDB para '%s': %s", filename, e)
            metadata = None

        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning(
                "encontrado IMDB no encontró '%s', se insertará como local", filename
            )

        # 4. Descargar y convertir poster de IMDB a AVIF (data URL)
        poster_data_url = None
        if metadata and metadata.get("Poster") and metadata["Poster"] != "N/A":
            try:
                avif_bytes = await self._poster.download_and_convert_to_avif(
                    metadata["Poster"]
                )
                if avif_bytes:
                    b64 = base64.b64encode(avif_bytes).decode("ascii")
                    poster_data_url = f"data:image/avif;base64,{b64}"
                    logger.info(
                        "Poster AVIF creado para '%s' (%d bytes)",
                        filename,
                        len(avif_bytes),
                    )
                else:
                    logger.warning(
                        "No se pudo convertir poster a AVIF para '%s'", filename
                    )
            except Exception as e:
                logger.error(
                    "Error convirtiendo poster a AVIF para '%s': %s", filename, e
                )

        # Rate limiting: 1s entre descargas de póster para evitar baneo de IMDb
        await asyncio.sleep(self._poster_delay_seconds)

        # 5. Crear película con metadata_source apropiado
        metadata_source = "imdb" if metadata else "local"

        # Género: prioridad IMDB; si falló IMDB, se usa la carpeta padre
        # del filesystem (igual que organiza el legacy: action, comedia, terror...)
        imdb_genre = metadata["Genre"] if metadata else None
        category = self._extract_category_from_path(file_path)
        genre = imdb_genre or category

        new_movie = Movie(
            title=movie_name.title,
            year=movie_name.year,
            path=file_path,
            filename=filename,
            thumbnail=metadata["Poster"] if metadata else None,
            duration=int(metadata["Runtime"].split()[0])
            if metadata and metadata.get("Runtime") not in (None, "N/A")
            else None,
            size=os.path.getsize(file_path) if os.path.exists(file_path) else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            genre=genre,
            director=metadata["Director"] if metadata else None,
            actors=metadata["Actors"] if metadata else None,
            poster=poster_data_url,
            imdb_rating=float(metadata["imdbRating"])
            if metadata and metadata.get("imdbRating") not in (None, "N/A")
            else None,
            runtime=int(metadata["Runtime"].split()[0])
            if metadata and metadata.get("Runtime") not in (None, "N/A")
            else None,
            language=metadata["Language"] if metadata else None,
            country=metadata["Country"] if metadata else None,
            awards=metadata["Awards"] if metadata else None,
            box_office=metadata["BoxOffice"] if metadata else None,
            production=metadata["Production"] if metadata else None,
            codec=None,
            resolution=None,
            is_optimized=movie_name.is_optimized,
            optimized_profile=None,
            metadata_source=metadata_source,
            trailer_url=metadata.get("Trailer") if metadata else None,
        )

        # Si el imdb_id ya existe en otra película (dos archivos con la misma
        # película), actualizar la existente en lugar de insertar duplicado.
        # Esto respeta el UNIQUE(imdb_id) de la tabla movies.
        if new_movie.imdb_id:
            existing_by_imdb = self._movie_reader.get_by_imdb_id(new_movie.imdb_id)
            if existing_by_imdb is not None:
                ImdbMetadataMapper.copy_movie_fields(existing_by_imdb, new_movie)
                self._movie_writer.update(existing_by_imdb)
                result.updated += 1
                logger.info(
                    "Película '%s' actualizada (imdb_id ya existía): %s",
                    filename,
                    new_movie.imdb_id,
                )
                return

        try:
            self._movie_writer.save(new_movie)
        except Exception as e:
            if not self._is_integrity_conflict(e):
                raise
            # Cualquier violación de constraint (UNIQUE path/filename/imdb_id,
            # NOT NULL path/filename/title) → log WARNING, continuar.
            # El rollback/limpieza de sesión se delega al límite transaccional
            # correspondiente (repositorio/UoW o manejador de error superior).
            error_msg = str(getattr(e, "orig", e))
            logger.warning(
                "Conflicto de integridad sincronizando '%s': %s", filename, error_msg
            )
            self._safe_rollback(self._movie_writer)
            result.skipped += 1
            result.errors.append({"file": file_path, "error": error_msg})
            return

        result.created += 1
        logger.info(
            "Película '%s' creada con metadata_source=%s", filename, metadata_source
        )

    async def try_enrich_existing_movie(self, movie: Movie, result: Any) -> bool:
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
        except Exception as e:
            logger.error(
                "Error obteniendo metadatos IMDB para '%s': %s", movie.title, e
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

    def _relocate(self, movie: Movie, file_path: str, result: Any) -> bool:
        """Archivo movido o renombrado: la fila conserva su id y sus datos.

        Sin esto la limpieza de huérfanos borraría la película y, con ella,
        el progreso, los favoritos y los comentarios.
        """
        if movie.path == file_path or os.path.exists(movie.path):
            return False
        logger.info("Película movida: '%s' -> '%s'", movie.path, file_path)
        movie.path = file_path
        movie.filename = os.path.basename(file_path)
        movie.is_optimized = self._parser.parse_movie(movie.filename).is_optimized
        self._movie_writer.update(movie)
        result.updated += 1
        return True

    def _find_by_title_and_year(self, title: str, year: int | None) -> list[Movie]:
        """Misma película con otro nombre de archivo: título exacto y año."""
        return [
            m
            for m in self._movie_reader.search(title)
            if m.title.casefold() == title.casefold() and m.year == year
        ]

    def find_existing_movie_by_filename(self, filename: str) -> Movie | None:
        """Busca película existente por nombre de archivo (clave de identidad)."""
        name = self._parser.parse_movie(filename).title
        results = self._movie_reader.search(name)
        for m in results:
            if m.filename == filename:
                return m
        return None
