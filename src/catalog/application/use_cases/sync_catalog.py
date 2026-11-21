"""Caso de uso: Sincronización del catálogo (pipeline de filesystem → metadatos → BD).

NO crea tablas nuevas. Usa entidades de catálogo existentes con metadata_source.
IDEMPOTENTE: no duplica entradas en dobles clics ni reintentos.

Los pósters se descargan server-to-server durante la sincronización, se
convierten a AVIF y se guardan en Base64 (data URL) en la BD. El frontend
lee el Base64 directamente: 0 peticiones a IMDb al cargar el catálogo.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
from typing import Any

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
        """Encuentra todos los archivos de video en una carpeta (recorre subcarpetas).

        Sólo incluye archivos que estén dentro de subcarpetas (no en el nivel
        raíz), para evitar que la propia carpeta raíz (ej. "/series") sea
        tomada como nombre de serie.
        """
        files: list[str] = []
        if not base_path:
            logger.warning("Carpeta de sincronización no configurada: %s", base_path)
            return files
        base_path_obj = os.path.expanduser(base_path)
        if not os.path.exists(base_path_obj):
            logger.warning("Carpeta %s no existe: %s", base_path, base_path_obj)
            return files

        for root, _, filenames in os.walk(base_path_obj):
            # Saltar el nivel raíz: sus archivos no se procesan, pero os.walk
            # sigue recursando en subdirectorios.
            if os.path.normpath(root) == os.path.normpath(base_path_obj):
                continue

            # Archivos en subdirectorios (serie/S01/archivo.mp4): sí incluyen
            for filename in filenames:
                if self._is_video_file(filename):
                    files.append(os.path.join(root, filename))
        return files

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
        groups: dict = {}
        for file_path in serie_files:
            serie_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))
            groups.setdefault(serie_name, []).append(file_path)
        return groups

    def _discover_episodes(self, episode_files: list[str]) -> list[Episode]:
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

    @staticmethod
    def _is_video_file(filename: str) -> bool:
        video_extensions = {".mp4", ".mkv", ".avi", ".m4v", ".wmv", ".flv", ".webm"}
        return os.path.splitext(filename.lower())[1] in video_extensions

    def _extract_category_from_path(self, file_path: str) -> str | None:
        """Extrae la categoría (carpeta padre inmediata) de la ruta del archivo.

        El legacy organiza las películas por carpeta (action, comedia, terror...).
        Esta carpeta se reutiliza como género cuando encontrado IMDB no provee metadatos.
        """
        if not self._movies_folder:
            return None
        try:
            rel = os.path.relpath(file_path, self._movies_folder)
            parts = rel.split(os.sep)
            if len(parts) > 1:
                return parts[0]
        except ValueError:
            return None
        return None

    async def _sync_single_movie(self, file_path: str, result: SyncResult):
        """Sincroniza una sola película desde el filesystem."""
        filename = os.path.basename(file_path)
        movie_name = self._parser.parse_movie(filename)

        # 1. Verificar si ya existe en la base de datos por filename (clave de identidad)
        existing = self._find_existing_movie_by_filename(filename)
        if existing:
            # Backfill: si ya existe pero le faltan metadatos (plot) y tiene imdb_id,
            # enriquecer desde IMDb y persistir, igual que lo hace el legacy en la
            # tabla de catálogo. Así el detalle lee siempre de la BD.
            if existing.imdb_id and existing.plot is None:
                enriched = await self._try_enrich_existing_movie(existing, result)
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
        search_results = self._movie_reader.search(movie_name.title)
        if search_results:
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
        await asyncio.sleep(_POSTER_DOWNLOAD_DELAY_SECONDS)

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
                self._copy_movie_fields(existing_by_imdb, new_movie)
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

    @staticmethod
    def _copy_movie_fields(dest: Movie, src: Movie) -> None:
        """Copia todos los campos de `src` a `dest`, conservando el id de `dest`.

        Se usa cuando el imdb_id ya existe en otra fila: actualizamos la
        existente con los metadatos del nuevo archivo en lugar de insertar un
        duplicado que violaría UNIQUE(imdb_id).
        """
        dest.title = src.title
        dest.year = src.year
        dest.path = src.path
        dest.filename = src.filename
        dest.thumbnail = src.thumbnail
        dest.duration = src.duration
        dest.size = src.size
        dest.imdb_id = src.imdb_id
        dest.plot = src.plot
        dest.genre = src.genre
        dest.director = src.director
        dest.actors = src.actors
        dest.poster = src.poster
        dest.imdb_rating = src.imdb_rating
        dest.runtime = src.runtime
        dest.language = src.language
        dest.country = src.country
        dest.awards = src.awards
        dest.box_office = src.box_office
        dest.production = src.production
        dest.trailer_url = src.trailer_url
        dest.metadata_source = src.metadata_source
        dest.is_optimized = src.is_optimized
        dest.optimized_profile = src.optimized_profile
        dest.codec = src.codec
        dest.resolution = src.resolution

    async def _try_enrich_existing_movie(
        self, movie: Movie, result: SyncResult
    ) -> bool:
        """Intenta enriquecer una película existente desde IMDb por imdb_id.

        Se activa cuando falta al menos un campo clave (plot, género, director,
        actores, calificación o duración). Aplica todos los campos que IMDb
        provea sin sobrescribir los que ya tiene la BD. Solo se marca
        metadata_source="imdb" cuando realmente se obtuvo la sinopsis.
        """
        if not self._needs_backfill_movie(movie):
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

        changed = self._apply_imdb_movie(movie, metadata)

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

    async def _try_enrich_existing_serie(
        self, serie: Serie, result: SyncResult
    ) -> bool:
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

    @staticmethod
    def _needs_backfill_movie(movie: Movie) -> bool:
        """True si la película le falta al menos un campo clave de IMDb."""
        return any(
            getattr(movie, field) in (None, "")
            for field in (
                "plot",
                "genre",
                "director",
                "actors",
                "imdb_rating",
                "runtime",
            )
        )

    @staticmethod
    def _needs_backfill_serie(serie: Serie) -> bool:
        """True si la serie le falta al menos un campo clave de IMDb."""
        return any(
            getattr(serie, field) in (None, "")
            for field in ("plot", "genre", "creator", "actors", "imdb_rating")
        )

    @staticmethod
    def _apply_fields(obj, mapping: dict) -> bool:
        """Aplica pares campo->valor a un objeto sin sobrescribir lo ya lleno.

        Retorna True si se modificó al menos un campo.
        """
        changed = False
        for field, value in mapping.items():
            if not hasattr(obj, field):
                continue
            current = getattr(obj, field)
            if value not in (None, "", "N/A") and current in (None, ""):
                setattr(obj, field, value)
                changed = True
        return changed

    @staticmethod
    def _apply_imdb_movie(movie: Movie, metadata: dict) -> bool:
        """Aplica los campos de texto de IMDb a una película existente."""
        mapping = {
            "plot": metadata.get("Plot"),
            "genre": metadata.get("Genre"),
            "director": metadata.get("Director"),
            "actors": metadata.get("Actors"),
            "language": metadata.get("Language"),
            "country": metadata.get("Country"),
            "awards": metadata.get("Awards"),
            "box_office": metadata.get("BoxOffice"),
            "production": metadata.get("Production"),
            "poster": metadata.get("Poster"),
            "trailer": metadata.get("Trailer"),
        }
        changed = SyncCatalogUseCase._apply_fields(movie, mapping)

        year = metadata.get("Year")
        if year not in (None, "", "N/A") and movie.year is None:
            try:
                movie.year = int(str(year).split("–")[0].strip())
                changed = True
            except (TypeError, ValueError):
                pass

        rating = metadata.get("imdbRating")
        if rating not in (None, "", "N/A") and movie.imdb_rating is None:
            try:
                movie.imdb_rating = float(rating)
                changed = True
            except (TypeError, ValueError):
                pass

        runtime = metadata.get("Runtime")
        if runtime not in (None, "", "N/A") and movie.runtime is None:
            try:
                movie.runtime = int(str(runtime).split()[0])
                changed = True
            except (TypeError, ValueError):
                pass

        return changed

    @staticmethod
    def _apply_imdb_serie(serie: Serie, metadata: dict) -> bool:
        """Aplica los campos de texto de IMDb a una serie existente."""
        mapping = {
            "plot": metadata.get("Plot"),
            "genre": metadata.get("Genre"),
            "creator": metadata.get("Director"),
            "actors": metadata.get("Actors"),
            "poster": metadata.get("Poster"),
            "trailer": metadata.get("Trailer"),
        }
        changed = SyncCatalogUseCase._apply_fields(serie, mapping)

        year = metadata.get("Year")
        if year not in (None, "", "N/A") and serie.year_start is None:
            try:
                serie.year_start = int(str(year).split("–")[0].strip())
                changed = True
            except (TypeError, ValueError):
                pass

        rating = metadata.get("imdbRating")
        if rating not in (None, "", "N/A") and serie.imdb_rating is None:
            try:
                serie.imdb_rating = float(rating)
                changed = True
            except (TypeError, ValueError):
                pass

        return changed

    async def _sync_single_serie(
        self, serie_name: str, episode_files: list[str], result: SyncResult
    ):
        """Sincroniza una serie y sus episodios desde el filesystem."""
        # 1. Descubrir episodios del filesystem
        episodes = self._discover_episodes(episode_files)
        total_seasons = (
            max((ep.season for ep in episodes), default=None) if episodes else None
        )

        # 2. Verificar si ya existe en la base de datos por nombre de serie
        existing = self._find_existing_serie_by_name(serie_name)
        if existing:
            # Backfill de metadatos si falta algo
            if existing.imdb_id and self._needs_backfill_serie(existing):
                await self._try_enrich_existing_serie(existing, result)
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
            existing = self._find_existing_serie_by_name(serie_name)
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

    def _find_existing_movie_by_filename(self, filename: str) -> Movie | None:
        """Busca película existente por nombre de archivo (clave de identidad)."""
        name = self._parser.parse_movie(filename).title
        results = self._movie_reader.search(name)
        for m in results:
            if m.filename == filename:
                return m
        return None

    def _find_existing_serie_by_name(self, name: str) -> Serie | None:
        """Busca serie existente por nombre (clave de identidad)."""
        results = self._serie_reader.search(name)
        for s in results:
            if s.name == name:
                return s
        return None
