"""Caso de uso US-007: Ver ficha de contenido"""
import logging

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader, IMovieWriter
from src.catalog.domain.ports.out.services import IMetadataProvider
from src.shared.exceptions import NotFoundException

logger = logging.getLogger(__name__)


class GetMovieDetailUseCase:
    """Recupera la ficha completa de una película.

    Cuando falta la sinopsis (`plot is None`) y la película tiene `imdb_id`,
    enriquece los metadatos desde IMDb (plot, género, director, actores,
    calificación y duración), los persiste con `metadata_source="imdb"` y
    devuelve la entidad enriquecida. Si ya hay plot o no hay imdb_id, se
    devuelve la ficha local sin llamar a IMDb.
    """

    def __init__(
        self,
        movie_reader: IMovieReader,
        movie_writer: IMovieWriter,
        metadata_provider: IMetadataProvider,
    ):
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer
        self._metadata = metadata_provider

    async def execute(self, movie_id: str) -> Movie:
        """
        Recupera la ficha de una película por identificador.

        Args:
            movie_id: Identificador de la película.

        Returns:
            Entidad `Movie` con metadatos e imágenes (enriquecida desde IMDb
            cuando faltan y hay imdb_id).

        Raises:
            ValueError: si el identificador está vacío.
            NotFoundException: si la película no existe.
        """
        identifier = (movie_id or "").strip()
        if not identifier:
            raise ValueError("movie_id no puede estar vacío")

        movie = self._movie_reader.get_by_id(identifier)
        if movie is None:
            raise NotFoundException(f"Película no encontrada: {movie_id}")

        # Enriquecer desde IMDb solo si falta la sinopsis y hay imdb_id
        if movie.plot is None and movie.imdb_id:
            metadata = await self._fetch_metadata_safe(movie)
            if metadata:
                movie = self._enrich_from_imdb(movie, metadata)
                # Solo persistir y marcar como imdb si realmente se obtuvo la sinopsis
                if movie.plot is not None:
                    movie.metadata_source = "imdb"
                    self._movie_writer.update(movie)

        return movie

    async def _fetch_metadata_safe(self, movie: Movie):
        """Llama a IMDb sin romper el flujo si el servicio falla."""
        try:
            return await self._metadata.fetch_metadata(
                title=movie.title,
                imdb_id=movie.imdb_id,
                media_type="movie",
            )
        except Exception as exc:  # IMDb no debe bloquear la ficha
            logger.warning("[IMDB] Error enriqueciendo '%s': %s", movie.title, exc)
            return None

    @staticmethod
    def _enrich_from_imdb(movie: Movie, metadata: dict) -> Movie:
        """Aplica los campos de texto de IMDb a la entidad (no toca el poster)."""

        def _val(key):
            v = metadata.get(key)
            return v if v not in (None, "", "N/A") else None

        movie.plot = _val("Plot") or movie.plot
        movie.genre = _val("Genre") or movie.genre
        movie.director = _val("Director") or movie.director
        movie.actors = _val("Actors") or movie.actors

        rating = metadata.get("imdbRating")
        if rating not in (None, "", "N/A"):
            try:
                movie.imdb_rating = float(rating)
            except (TypeError, ValueError):
                pass

        runtime = metadata.get("Runtime")
        if runtime not in (None, "", "N/A"):
            try:
                movie.runtime = int(str(runtime).split()[0])
            except (TypeError, ValueError):
                pass

        return movie
