"""Caso de uso: Sincronización del catálogo (pipeline de filesystem → metadatos → BD).

NO crea tablas nuevas. Usa entidades de catálogo existentes con metadata_source.
IDEMPOTENTE: no duplica entradas en dobles clics ni reintentos.

Los pósters se descargan server-to-server durante la sincronización, se
convierten a AVIF y se guardan en Base64 (data URL) en la BD. El frontend
lee el Base64 directamente: 0 peticiones a IMDb al cargar el catálogo.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from src.catalog.application.services.catalog_file_scanner import (
    CatalogFileScanner,
)
from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.application.services.movie_sync_processor import (
    MovieSyncProcessor,
)
from src.catalog.application.services.serie_sync_processor import (
    SerieSyncProcessor,
)
from src.catalog.domain.models import Episode, Movie, Serie
from src.catalog.domain.ports.out.cache.i_catalog_cache import ICatalogCache
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser

# Rate limiting: 1 segundo entre descargas de póster para evitar baneo de IMDb
_POSTER_DOWNLOAD_DELAY_SECONDS = 1.0

logger = logging.getLogger(__name__)

# Sincronización asíncrona: el caso de uso y el endpoint admin deben ser async
# para poder await los servicios de IMDB y poster (fetch_metadata, download_and_convert_to_avif).


class SyncResult:
    """Resultado de la sincronización del catálogo."""

    def __init__(self):
        self.processed = 0  # total de archivos vistos
        self.created = 0  # nuevos insertados
        self.updated = 0  # existentes actualizados
        self.skipped = 0  # ya estaban, no se tocaron
        self.deleted = 0  # huérfanos eliminados (archivo desaparecido de FS)
        self.errors = []  # lista de errores encontrados
        self.imdb_success = 0
        self.imdb_failures = 0

    def dict(self) -> dict:
        return {
            "processed": self.processed,
            "created": self.created,
            "updated": self.updated,
            "skipped": self.skipped,
            "deleted": self.deleted,
            "errors": self.errors,
            "imdb_success": self.imdb_success,
            "imdb_failures": self.imdb_failures,
        }


class SyncCatalogUseCase:
    """Orquesta el pipeline: barrido FS → comparación BD → metadatos → persistencia.

    Idempotencia:
    - Clave de identidad: filename + path (no el título).
    - Si ya existe en BD → se omite (no se toca).
    - Si no existe → se inserta.
    - Si hay conflicto de integridad en inserción concurrente/reintento → se trata como "ya existía".
    - Limpieza de huérfanos: registros en BD cuyo archivo desapareció del FS se eliminan.

    Dependencias externas (rutas, caché, metadatos, pósters, filesystem) se reciben
    explícitamente por puertos/contratos para mantener la capa de aplicación
    desacoplada de infraestructura y frameworks.
    """

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        serie_reader: ISerieReader,
        serie_writer: ISerieWriter,
        metadata_provider: IMetadataProvider,
        poster_service: IPosterService,
        filename_parser: MediaFilenameParser,
        movies_folder: str | None = None,
        series_folder: str | None = None,
        catalog_cache: ICatalogCache | None = None,
        file_scanner: CatalogFileScanner | None = None,
        movie_sync_processor: MovieSyncProcessor | None = None,
        serie_sync_processor: SerieSyncProcessor | None = None,
    ):
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider
        self._poster = poster_service
        self._parser = filename_parser
        self._movies_folder = movies_folder
        self._series_folder = series_folder
        self._catalog_cache = catalog_cache
        self._file_scanner = file_scanner or CatalogFileScanner(
            movies_folder=movies_folder
        )
        self._movie_sync_processor = movie_sync_processor or MovieSyncProcessor(
            movie_reader=movie_reader,
            movie_writer=movie_writer,
            metadata_provider=metadata_provider,
            poster_service=poster_service,
            filename_parser=filename_parser,
            extract_category_from_path=lambda path: self._extract_category_from_path(
                path
            ),
            is_integrity_conflict=lambda exc: self._is_integrity_conflict(exc),
            safe_rollback=lambda writer: self._safe_rollback(writer),
            poster_delay_seconds=_POSTER_DOWNLOAD_DELAY_SECONDS,
        )
        self._serie_sync_processor = serie_sync_processor or SerieSyncProcessor(
            serie_reader=serie_reader,
            serie_writer=serie_writer,
            metadata_provider=metadata_provider,
            filename_parser=filename_parser,
            extract_category_from_path=lambda path: self._extract_category_from_path(
                path
            ),
            is_integrity_conflict=lambda exc: self._is_integrity_conflict(exc),
            safe_rollback=lambda writer: self._safe_rollback(writer),
        )

    @staticmethod
    def _is_integrity_conflict(exc: BaseException) -> bool:
        """Detecta conflictos de integridad sin acoplarse a SQLAlchemy."""
        name = exc.__class__.__name__
        if name in {"IntegrityError", "UniqueViolation", "PersistenceConflictError"}:
            return True
        for cls in exc.__class__.__mro__:
            if cls.__name__ == "IntegrityError":
                return True
        return False

    async def execute(self) -> SyncResult:
        result = SyncResult()

        # 0. Backfill de metadatos locales: sanear registros existentes con
        #    metadata_source='local' antes de procesar archivos nuevos.
        await self._backfill_local_metadata(result)

        # 1. Barrido de archivos de películas (recorre subcarpetas)
        movie_files = self._find_all_video_files(self._movies_folder)
        result.processed += len(movie_files)

        for file_path in movie_files:
            try:
                await self._sync_single_movie(file_path, result)
            except Exception as e:
                logger.error("Error sincronizando %s: %s", file_path, e)
                result.errors.append({"file": file_path, "error": str(e)})
                if self._is_integrity_conflict(e):
                    self._safe_rollback(self._movie_writer)
                else:
                    self._safe_rollback(self._movie_writer)

        # 2. Barrido de archivos de series (agrupados por serie, con episodios)
        serie_files = self._find_all_video_files(self._series_folder)
        result.processed += len(serie_files)
        serie_groups = self._group_episode_files_by_serie(serie_files)
        for serie_name, files in serie_groups.items():
            try:
                await self._sync_single_serie(serie_name, files, result)
            except Exception as e:
                logger.error("Error sincronizando serie %s: %s", serie_name, e)
                result.errors.append({"file": serie_name, "error": str(e)})
                self._safe_rollback(self._serie_writer)

        # 3. Limpieza de huérfanos: eliminar de BD registros cuyo archivo
        #    ya no existe en el filesystem (películas y series).
        #    Salvaguarda: si el barrido de una raíz no encuentra ningún archivo,
        #    la limpieza de esa raíz se omite. Una raíz vacía o mal montada no
        #    debe borrar el catálogo completo.
        if movie_files:
            await self._remove_orphan_movies(result)
        else:
            logger.warning(
                "Barrido de películas sin archivos en %s: se omite la limpieza de huérfanos",
                self._movies_folder,
            )
        if serie_files:
            await self._remove_orphan_series(result)
        else:
            logger.warning(
                "Barrido de series sin archivos en %s: se omite la limpieza de huérfanos",
                self._series_folder,
            )

        self._invalidate_catalog_cache()
        return result

    def _invalidate_catalog_cache(self) -> None:
        if self._catalog_cache is None:
            return
        try:
            self._catalog_cache.invalidate_all()
        except Exception:
            logger.warning(
                "No se pudo invalidar la caché de catálogo",
                exc_info=True,
            )

    @staticmethod
    def _safe_rollback(writer: Any) -> None:
        rollback = getattr(writer, "rollback", None)
        if callable(rollback):
            try:
                rollback()
            except Exception:
                logger.warning(
                    "No se pudo ejecutar rollback del repositorio de sincronización",
                    exc_info=True,
                )

    async def _backfill_local_metadata(self, result: SyncResult) -> None:
        """Backfill de metadatos desde IMDb para registros locales existentes.

        Recorre todas las películas y series con metadata_source='local',
        consulta IMDb por título+año (imdb_id si existe) y, si hay resultados,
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

    def _find_all_video_files(self, base_path: str | None) -> list[str]:
        """Encuentra todos los archivos de video en una carpeta (recorre subcarpetas)."""
        return self._file_scanner.find_all_video_files(
            base_path, is_video_file=self._is_video_file
        )

    async def _remove_orphan_movies(self, result: SyncResult) -> None:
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

    async def _remove_orphan_series(self, result: SyncResult) -> None:
        """Elimina de BD las series cuyo archivo ya no existe en el filesystem."""
        all_series = self._serie_reader.list_all()
        for serie in all_series:
            if not os.path.exists(serie.path):
                self._serie_writer.delete(serie.id)
                result.deleted += 1
                logger.info(
                    "Serie huérfana eliminada de BD: '%s' (archivo desaparecido: %s)",
                    serie.name,
                    serie.path,
                )

    @staticmethod
    def _group_episode_files_by_serie(serie_files: list[str]) -> dict:
        """Agrupa archivos de episodio por nombre de serie (carpeta raíz de la serie)."""
        # NOTE: This staticmethod is called from execute() before self is fully available.
        # For compatibility, we keep the original implementation here.
        # The processor has an equivalent staticmethod but execute() calls this directly.
        groups: dict = {}
        for file_path in serie_files:
            serie_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))
            groups.setdefault(serie_name, []).append(file_path)
        return groups

    def _discover_episodes(self, episode_files: list[str]) -> list[Episode]:
        """Parse archivos de episodio y devuelve entidades Episode ordenadas."""
        return self._serie_sync_processor.discover_episodes(episode_files)

    @staticmethod
    def _is_video_file(filename: str) -> bool:
        return CatalogFileScanner.is_video_file(filename)

    def _extract_category_from_path(self, file_path: str) -> str | None:
        """Extrae la categoría (carpeta padre inmediata) de la ruta del archivo."""
        return self._file_scanner.extract_category_from_path(file_path)

    async def _sync_single_movie(self, file_path: str, result: SyncResult):
        """Sincroniza una sola película desde el filesystem."""
        await self._movie_sync_processor.sync_single_movie(file_path, result)

    @staticmethod
    def _copy_movie_fields(dest: Movie, src: Movie) -> None:
        """Copia todos los campos de `src` a `dest`, conservando el id de `dest`."""
        ImdbMetadataMapper.copy_movie_fields(dest, src)

    async def _try_enrich_existing_movie(
        self, movie: Movie, result: SyncResult
    ) -> bool:
        """Intenta enriquecer una película existente desde IMDb por imdb_id."""
        return await self._movie_sync_processor.try_enrich_existing_movie(movie, result)

    async def _try_enrich_existing_serie(
        self, serie: Serie, result: SyncResult
    ) -> bool:
        """Intenta enriquecer una serie existente desde IMDb por imdb_id."""
        return await self._serie_sync_processor.try_enrich_existing_serie(serie, result)

    @staticmethod
    def _needs_backfill_movie(movie: Movie) -> bool:
        """True si la película le falta al menos un campo clave de IMDb."""
        return ImdbMetadataMapper.needs_backfill_movie(movie)

    @staticmethod
    def _needs_backfill_serie(serie: Serie) -> bool:
        """True si la serie le falta al menos un campo clave de IMDb."""
        return ImdbMetadataMapper.needs_backfill_serie(serie)

    @staticmethod
    def _apply_fields(obj, mapping: dict) -> bool:
        """Aplica pares campo->valor a un objeto sin sobrescribir lo ya lleno."""
        return ImdbMetadataMapper.apply_fields(obj, mapping)

    @staticmethod
    def _apply_imdb_movie(movie: Movie, metadata: dict) -> bool:
        """Aplica los campos de texto de IMDb a una película existente."""
        return ImdbMetadataMapper.apply_imdb_movie(movie, metadata)

    @staticmethod
    def _apply_imdb_serie(serie: Serie, metadata: dict) -> bool:
        """Aplica los campos de texto de IMDb a una serie existente."""
        return ImdbMetadataMapper.apply_imdb_serie(serie, metadata)

    async def _sync_single_serie(
        self, serie_name: str, episode_files: list[str], result: SyncResult
    ):
        """Sincroniza una serie y sus episodios desde el filesystem."""
        await self._serie_sync_processor.sync_single_serie(
            serie_name, episode_files, result
        )

    def _find_existing_serie_by_name(self, name: str) -> Serie | None:
        """Busca serie existente por nombre (clave de identidad)."""
        return self._serie_sync_processor.find_existing_serie_by_name(name)
