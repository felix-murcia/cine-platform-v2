"""Caso de uso: Sincronización del catálogo (pipeline de filesystem → metadatos → BD).

NO crea tablas nuevas. Usa entidades de catálogo existentes con metadata_source.
IDEMPOTENTE: no duplica entradas en dobles clics ni reintentos.

Los pósters se descargan server-to-server durante la sincronización, se
convierten a AVIF y se guardan en Base64 (data URL) en la BD. El frontend
lee el Base64 directamente: 0 peticiones a IMDb al cargar el catálogo.
"""

from __future__ import annotations

import asyncio  # noqa: F401 - required for monkeypatch seam in tests
import logging

from src.catalog.application.services.cache_invalidator import (
    CacheInvalidator,
)
from src.catalog.application.services.catalog_file_scanner import (
    CatalogFileScanner,
)
from src.catalog.application.services.catalog_orphan_cleaner import (
    CatalogOrphanCleaner,
)
from src.catalog.application.services.episode_file_grouper import (
    EpisodeFileGrouper,
)
from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.application.services.local_metadata_backfill_processor import (
    LocalMetadataBackfillProcessor,
)
from src.catalog.application.services.movie_sync_processor import (
    MovieSyncProcessor,
)
from src.catalog.application.services.serie_sync_processor import (
    SerieSyncProcessor,
)
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.cache.i_catalog_cache import ICatalogCache
from src.catalog.domain.ports.out.repositories import (
    IMovieReader,
    IMovieWriter,
    ISerieReader,
    ISerieWriter,
)
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.kernel.files import IFileSystem
from src.shared.kernel.unit_of_work import UnitOfWork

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
        local_metadata_backfill_processor: LocalMetadataBackfillProcessor | None = None,
        catalog_orphan_cleaner: CatalogOrphanCleaner | None = None,
        episode_file_grouper: EpisodeFileGrouper | None = None,
        cache_invalidator: CacheInvalidator | None = None,
        *,
        files: IFileSystem,
        unit_of_work: UnitOfWork,
    ):
        self._unit_of_work = unit_of_work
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
            files, movies_folder=movies_folder
        )
        self._movie_sync_processor = (
            movie_sync_processor or self._build_movie_sync_processor(files)
        )
        self._serie_sync_processor = (
            serie_sync_processor or self._build_serie_sync_processor(files)
        )
        self._local_metadata_backfill_processor = (
            local_metadata_backfill_processor or self._build_backfill_processor()
        )
        self._catalog_orphan_cleaner = (
            catalog_orphan_cleaner or self._build_orphan_cleaner(files)
        )
        self._episode_file_grouper = episode_file_grouper or EpisodeFileGrouper(
            filename_parser=filename_parser
        )
        self._cache_invalidator = cache_invalidator or CacheInvalidator(
            catalog_cache=catalog_cache
        )

    def _build_movie_sync_processor(self, files: IFileSystem) -> MovieSyncProcessor:
        return MovieSyncProcessor(
            files=files,
            movie_reader=self._movie_reader,
            movie_writer=self._movie_writer,
            metadata_provider=self._metadata,
            poster_service=self._poster,
            filename_parser=self._parser,
            extract_category_from_path=lambda path: self._extract_category_from_path(
                path
            ),
            is_integrity_conflict=lambda exc: self._is_integrity_conflict(exc),
            safe_rollback=self._safe_rollback,
            poster_delay_seconds=_POSTER_DOWNLOAD_DELAY_SECONDS,
        )

    def _build_serie_sync_processor(self, files: IFileSystem) -> SerieSyncProcessor:
        return SerieSyncProcessor(
            serie_reader=self._serie_reader,
            serie_writer=self._serie_writer,
            metadata_provider=self._metadata,
            filename_parser=self._parser,
            extract_category_from_path=lambda path: self._extract_category_from_path(
                path
            ),
            is_integrity_conflict=lambda exc: self._is_integrity_conflict(exc),
            safe_rollback=self._safe_rollback,
            request_delay_seconds=_POSTER_DOWNLOAD_DELAY_SECONDS,
            files=files,
            poster_service=self._poster,
        )

    def _build_backfill_processor(self) -> LocalMetadataBackfillProcessor:
        return LocalMetadataBackfillProcessor(
            movie_reader=self._movie_reader,
            movie_writer=self._movie_writer,
            serie_reader=self._serie_reader,
            serie_writer=self._serie_writer,
            metadata_provider=self._metadata,
            persist_item=self._persist_item,
            poster_service=self._poster,
        )

    def _build_orphan_cleaner(self, files: IFileSystem) -> CatalogOrphanCleaner:
        return CatalogOrphanCleaner(
            files=files,
            movie_reader=self._movie_reader,
            movie_writer=self._movie_writer,
            serie_reader=self._serie_reader,
            serie_writer=self._serie_writer,
            movies_folder=self._movies_folder,
            series_folder=self._series_folder,
        )

    @staticmethod
    def _is_integrity_conflict(exc: BaseException) -> bool:
        """Detecta conflictos de integridad sin acoplarse a SQLAlchemy."""
        name = exc.__class__.__name__
        if name in {"IntegrityError", "UniqueViolation", "PersistenceConflictError"}:
            return True
        return any(cls.__name__ == "IntegrityError" for cls in exc.__class__.__mro__)

    async def execute(self) -> SyncResult:
        result = SyncResult()

        # 0. Backfill de metadatos locales: sanear registros existentes con
        #    metadata_source='local' antes de procesar archivos nuevos.
        await self._backfill_local_metadata(result)

        movie_files = await self._sync_movies(result)
        serie_files = await self._sync_series(result)
        await self._remove_orphans(movie_files, serie_files, result)

        # La limpieza se confirma antes de invalidar la caché.
        self._commit()
        self._invalidate_catalog_cache()
        return result

    async def _sync_movies(self, result: SyncResult) -> list:
        # 1. Barrido de archivos de películas (recorre subcarpetas)
        movie_files = self._find_all_video_files(self._movies_folder)
        result.processed += len(movie_files)

        for file_path in movie_files:
            try:
                await self._sync_single_movie(file_path, result)
                self._commit()
            except Exception as e:
                logger.exception("Error sincronizando %s", file_path)
                result.errors.append({"file": file_path, "error": str(e)})
                self._safe_rollback()
        return movie_files

    async def _sync_series(self, result: SyncResult) -> list:
        # 2. Barrido de archivos de series (agrupados por serie, con episodios)
        serie_files = self._find_all_video_files(self._series_folder)
        result.processed += len(serie_files)
        serie_groups = self._group_episode_files_by_serie(serie_files)
        for serie_name, files in serie_groups.items():
            try:
                await self._sync_single_serie(serie_name, files, result)
                self._commit()
            except Exception as e:
                logger.exception("Error sincronizando serie %s", serie_name)
                result.errors.append({"file": serie_name, "error": str(e)})
                self._safe_rollback()
        return serie_files

    async def _remove_orphans(
        self, movie_files: list, serie_files: list, result: SyncResult
    ) -> None:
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
            await self._catalog_orphan_cleaner.remove_missing_episodes(result)
        else:
            logger.warning(
                "Barrido de series sin archivos en %s: se omite la limpieza de huérfanos",
                self._series_folder,
            )

    def _persist_item(self, operation, label: str, result: SyncResult) -> bool:
        """Persiste y confirma un elemento: un fallo solo deshace el suyo."""
        try:
            operation()
            self._commit()
        except Exception as e:
            logger.exception("Error persistiendo %s", label)
            result.errors.append({"file": label, "error": str(e)})
            self._safe_rollback()
            return False
        return True

    def _commit(self) -> None:
        self._unit_of_work.commit()

    def _invalidate_catalog_cache(self) -> None:
        """Invalida la caché de catálogo delegando a CacheInvalidator.

        Wrapper para compatibilidad con monkeypatch.
        """
        self._cache_invalidator.invalidate_all()

    def _safe_rollback(self) -> None:
        try:
            self._unit_of_work.rollback()
        except Exception:
            logger.warning(
                "No se pudo deshacer la transacción de sincronización",
                exc_info=True,
            )

    async def _backfill_local_metadata(self, result: SyncResult) -> None:
        """Backfill de metadatos desde IMDb para registros locales existentes.

        Recorre todas las películas y series con metadata_source='local',
        consulta IMDb por título+año y, si hay resultados,
        actualiza los campos y cambia metadata_source a 'imdb'. Si IMDb no
        devuelve resultados o falla la API, se mantiene como 'local' y se
        registra un WARNING para no perder el registro ni romper el proceso.

        Se ejecuta al principio de execute() para sanear lo que ya existe en
        BD antes de procesar los archivos nuevos del filesystem.
        """
        await self._local_metadata_backfill_processor.backfill_local_metadata(result)

    def _find_all_video_files(self, base_path: str | None) -> list[str]:
        """Encuentra todos los archivos de video en una carpeta (recorre subcarpetas)."""
        return self._file_scanner.find_all_video_files(
            base_path, is_video_file=self._is_video_file
        )

    async def _remove_orphan_movies(self, result: SyncResult) -> None:
        """Elimina de BD las películas cuyo archivo ya no existe en el filesystem."""
        await self._catalog_orphan_cleaner.remove_orphan_movies(result)

    async def _remove_orphan_series(self, result: SyncResult) -> None:
        """Elimina de BD las series cuyo directorio ya no existe en el filesystem."""
        await self._catalog_orphan_cleaner.remove_orphan_series(result)

    def _group_episode_files_by_serie(self, serie_files: list[str]) -> dict:
        """Agrupa archivos de episodio por nombre de serie (carpeta raíz de la serie).

        Wrapper que delega a EpisodeFileGrouper para compatibilidad con monkeypatch.
        """
        return self._episode_file_grouper.group_episode_files_by_serie(serie_files)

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
