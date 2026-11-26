"""Caso de uso: eliminar película."""

from src.catalog.domain.ports.out.repositories import IMovieWriter
from src.shared.exceptions import NotFoundException


class DeleteMovieUseCase:
    """Elimina una película y, con ella, todo lo que la referencia."""

    def __init__(self, movie_writer: IMovieWriter):
        self._movie_writer = movie_writer

    def execute(self, movie_id: str) -> None:
        if not self._movie_writer.delete(movie_id):
            raise NotFoundException("Movie", movie_id)
