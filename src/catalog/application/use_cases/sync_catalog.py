"""Caso de uso: Sincronización del catálogo (pipeline de filesystem → metadatos → DB).

NO crea tablas nuevas. Usa MovieModel/SerieModel existentes con metadata_source.
IDEMPOTENTE: no duplica entradas en dobles clics ni reintentos.
"""
import logging
import os
from typing import List, Optional

from sqlalchemy.exc import IntegrityError

from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.repositories import IMovieReader, IMovieWriter, ISerieReader, ISerieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

logger = logging.getLogger(__name__)


class SyncResult:
    """Resultado de la sincronización del catálogo."""

    def __init__(self):
        self.processed = 0      # total de archivos vistos
        self.created = 0        # nuevos insertados
        self.updated = 0        # existentes actualizados
        self.skipped = 0        # ya estaban, no se tocaron
        self.errors = []        # lista de errores encontrados
        self.imdb_success = 0
        self.imdb_failures = 0

    def dict(self) -> dict:
        return {
            "processed": self.processed,
            "created": self.created,
            "updated": self.updated,
            "skipped": self.skipped,
            "errors": self.errors,
            "imdb_success": self.imdb_success,
            "imdb_failures": self.imdb_failures,
        }


class SyncCatalogUseCase:
    """Orquesta el pipeline: barrido FS → comparación BD → IMDB → persistencia.

    Idempotencia:
    - Clave de identidad: filename + path (no el título).
    - Si ya existe en BD → se omite (no se toca).
    - Si no existe → se inserta.
    - Si hay doble clic o reintento (IntegrityError) → se trata como "ya existía".
    - Nunca se borran registros solo por no estar en el filesystem.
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
    ):
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer
        self._metadata = metadata_provider
        self._poster = poster_service
        self._parser = filename_parser

    def execute(self) -> SyncResult:
        result = SyncResult()

        # 1. Barrido de archivos de películas (recorre subcarpetas)
        movie_files = self._find_all_video_files(MOVIES_FOLDER)
        result.processed += len(movie_files)

        for file_path in movie_files:
            try:
                self._sync_single_movie(file_path, result)
            except IntegrityError as e:
                # Doble clic o reintento: la fila ya existe, se trata como skip
                logger.warning("Integridad duplicada al insertar '%s': %s", file_path, e)
                result.skipped += 1
                result.errors.append({"file": file_path, "error": str(e)})
            except Exception as e:
                logger.error("Error sincronizando %s: %s", file_path, e)
                result.errors.append({"file": file_path, "error": str(e)})
                self._movie_writer.rollback()

        # 2. Barrido de archivos de series (recorre subcarpetas)
        serie_files = self._find_all_video_files(SERIES_FOLDER)
        result.processed += len(serie_files)

        for file_path in serie_files:
            try:
                self._sync_single_serie(file_path, result)
            except IntegrityError as e:
                logger.warning("Integridad duplicada al insertar '%s': %s", file_path, e)
                result.skipped += 1
                result.errors.append({"file": file_path, "error": str(e)})
            except Exception as e:
                logger.error("Error sincronizando serie %s: %s", file_path, e)
                result.errors.append({"file": file_path, "error": str(e)})
                self._serie_writer.rollback()

        return result

    def _find_all_video_files(self, base_path: str) -> List[str]:
        """Encuentra todos los archivos de video en una carpeta (recorre subcarpetas)."""
        files = []
        base_path_obj = os.path.expanduser(base_path) if base_path else base_path
        if not os.path.exists(base_path_obj):
            logger.warning("Carpeta %s no existe: %s", base_path, base_path_obj)
            return files

        for root, _, filenames in os.walk(base_path_obj):
            for filename in filenames:
                if self._is_video_file(filename):
                    files.append(os.path.join(root, filename))
        return files

    @staticmethod
    def _is_video_file(filename: str) -> bool:
        video_extensions = {".mp4", ".mkv", ".avi", ".m4v", ".wmv", ".flv", ".webm"}
        return os.path.splitext(filename.lower())[1] in video_extensions

    @staticmethod
    def _extract_category_from_path(file_path: str) -> Optional[str]:
        """Extrae la categoría (carpeta padre inmediata) de la ruta del archivo.

        El legacy organiza las películas por carpeta (action, comedia, terror...).
        Esta carpeta se reutiliza como género cuando encontrado IMDB no provee metadatos.
        """
        try:
            rel = os.path.relpath(file_path, MOVIES_FOLDER)
            parts = rel.split(os.sep)
            if len(parts) > 1:
                return parts[0]
        except ValueError:
            pass
        return None

    def _sync_single_movie(self, file_path: str, result: SyncResult):
        """Sincroniza una sola película desde el filesystem."""
        filename = os.path.basename(file_path)
        movie_name = self._parser.parse_movie(filename)

        # 1. Verificar si ya existe en la base de datos por filename (clave de identidad)
        existing = self._find_existing_movie_by_filename(filename)
        if existing:
            logger.info("Película '%s' ya existe en BD, omitiendo", filename)
            result.skipped += 1
            return

        # 2. Buscar por título limpio en BD (por si cambió el nombre del archivo)
        search_results = self._movie_reader.search(movie_name.title)
        if search_results:
            logger.info("Película '%s' encontrada en BD por título, omitiendo", filename)
            result.skipped += 1
            return

        # 3. Llamar a IMDB para obtener metadatos
        metadata = self._metadata.fetch_metadata(title=movie_name.title)
        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning("encontrado IMDB no encontró '%s', se insertará como local", filename)

        # 4. Descargar y convertir poster de IMDB a AVIF (data URL)
        poster_data_url = None
        if metadata and metadata.get("Poster") and metadata["Poster"] != "N/A":
            avif_bytes = self._poster.download_and_convert_to_avif(metadata["Poster"])
            if avif_bytes:
                import base64
                b64 = base64.b64encode(avif_bytes).decode("ascii")
                poster_data_url = f"data:image/avif;base64,{b64}"
                logger.info("Poster AVIF creado para '%s' (%d bytes)", filename, len(avif_bytes))
            else:
                logger.warning("No se pudo convertir poster a AVIF para '%s'", filename)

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
            duration=int(metadata["Runtime"].split()[0]) if metadata and metadata.get("Runtime") else None,
            size=os.path.getsize(file_path) if os.path.exists(file_path) else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            genre=genre,
            director=metadata["Director"] if metadata else None,
            actors=metadata["Actors"] if metadata else None,
            poster=poster_data_url or (metadata["Poster"] if metadata else None),
            imdb_rating=float(metadata["imdbRating"]) if metadata and metadata.get("imdbRating") not in (None, "N/A") else None,
            runtime=int(metadata["Runtime"].split()[0]) if metadata and metadata.get("Runtime") else None,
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
        )

        self._movie_writer.save(new_movie)
        result.created += 1
        logger.info("Película '%s' creada con metadata_source=%s", filename, metadata_source)

    def _sync_single_serie(self, file_path: str, result: SyncResult):
        """Sincroniza una sola serie desde el filesystem."""
        filename = os.path.basename(file_path)
        # Estructura: .../Series/<Serie>/Sxx/<archivo>
        serie_name = os.path.basename(os.path.dirname(os.path.dirname(file_path)))

        # 1. Verificar si ya existe en la base de datos por nombre de serie
        existing = self._find_existing_serie_by_name(serie_name)
        if existing:
            logger.info("Serie '%s' ya existe en BD, omitiendo", serie_name)
            result.skipped += 1
            return

        # 2. Buscar por título limpio en BD
        search_results = self._serie_reader.search(serie_name)
        if search_results:
            logger.info("Serie '%s' encontrada en BD por título, omitiendo", serie_name)
            result.skipped += 1
            return

        # 3. Llamar a IMDB para obtener metadatos
        metadata = self._metadata.fetch_metadata(title=serie_name)
        if metadata:
            result.imdb_success += 1
        else:
            result.imdb_failures += 1
            logger.warning("encontrado IMDB no encontró '%s', se insertará como local", serie_name)

        # 4. Crear serie con metadata_source apropiado
        metadata_source = "imdb" if metadata else "local"

        new_serie = Serie(
            name=serie_name,
            year_start=int(metadata["Year"]) if metadata and metadata.get("Year") else None,
            year_end=None,
            path=file_path,
            thumbnail=metadata["Poster"] if metadata else None,
            imdb_id=metadata["imdbID"] if metadata else None,
            plot=metadata["Plot"] if metadata else None,
            genre=metadata["Genre"] if metadata else None,
            creator=None,
            actors=metadata["Actors"] if metadata else None,
            poster=metadata["Poster"] if metadata else None,
            imdb_rating=float(metadata["imdbRating"]) if metadata and metadata.get("imdbRating") not in (None, "N/A") else None,
            total_seasons=None,
        )

        self._serie_writer.save(new_serie)
        result.created += 1
        logger.info("Serie '%s' creada con metadata_source=%s", filename, metadata_source)

    def _find_existing_movie_by_filename(self, filename: str) -> Optional[Movie]:
        """Busca película existente por nombre de archivo (clave de identidad)."""
        name = self._parser.parse_movie(filename).title
        results = self._movie_reader.search(name)
        for m in results:
            if m.filename == filename:
                return m
        return None

    def _find_existing_serie_by_name(self, name: str) -> Optional[Serie]:
        """Busca serie existente por nombre (clave de identidad)."""
        results = self._serie_reader.search(name)
        for s in results:
            if s.name == name:
                return s
        return None
