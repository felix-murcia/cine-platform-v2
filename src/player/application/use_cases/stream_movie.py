"""Caso de uso US-008: Reproducir contenido"""

from src.catalog.domain.models import Movie
from src.player.application.dtos import StreamSource
from src.player.domain.models import MediaType
from src.player.domain.ports.out.repositories import IProgressRepository
from src.player.domain.ports.out.services import IFileFinder
from src.shared.exceptions import (
    ContentNotPlayableException,
    NotFoundException,
    ValidationException,
)

STREAM_MOVIE_PATH = "/api/v1/player/stream/movie/{movie_id}"


class StreamMovieUseCase:
    """Resuelve la fuente de reproducción de una película."""

    def __init__(
        self,
        movie_reader,
        progress_repository: IProgressRepository,
        file_finder: IFileFinder,
    ):
        self._movie_reader = movie_reader
        self._progress_repository = progress_repository
        self._file_finder = file_finder

    def execute(self, movie_id: str, user_id: str) -> StreamSource:
        """
        Resuelve la fuente de reproducción para un usuario.

        Args:
            movie_id: Identificador de la película.
            user_id: Identificador del usuario autenticado.

        Returns:
            Fuente de reproducción con archivo, tamaño y progreso previo.

        Raises:
            ValueError: si algún identificador está vacío.
            NotFoundException: si la película no existe.
            ContentNotPlayableException: si el archivo no está disponible.
        """
        movie_id = (movie_id or "").strip()
        user_id = (user_id or "").strip()
        if not movie_id:
            raise ValidationException("movie_id no puede estar vacío")
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        movie: Movie = self._movie_reader.get_by_id(movie_id)
        if movie is None:
            raise NotFoundException("Movie", movie_id)
        if not self._file_finder.file_exists(movie.path):
            raise ContentNotPlayableException("Movie", movie_id)

        progress = self._progress_repository.get_by_user_and_media(
            user_id, MediaType.MOVIE, movie_id
        )
        return StreamSource(
            movie=movie,
            stream_path=STREAM_MOVIE_PATH.format(movie_id=movie_id),
            file_size=self._file_finder.get_file_size(movie.path),
            progress=progress,
        )
