"""Caso de uso: crear película"""

from dataclasses import asdict

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieWriter
from src.shared.exceptions import ValidationException


class CreateMovieUseCase:
    """Crea una película a partir de un payload de entrada."""

    def __init__(self, movie_writer: IMovieWriter):
        self._movie_writer = movie_writer

    def execute(self, payload_dto) -> Movie:
        """
        Crea y persiste una película.

        Args:
            payload_dto: Objeto con los campos de la película (title es obligatorio).

        Returns:
            Entidad Movie guardada.

        Raises:
            ValueError: si el título está vacío.
        """
        title = (getattr(payload_dto, "title", "") or "").strip()
        if not title:
            raise ValidationException("title no puede estar vacío")

        movie = Movie(**self._payload_data(payload_dto))
        return self._movie_writer.save(movie)

    @staticmethod
    def _payload_data(payload_dto):
        dump = getattr(payload_dto, "model_dump", None)
        if callable(dump):
            return dump(exclude_unset=True)
        return asdict(payload_dto)
