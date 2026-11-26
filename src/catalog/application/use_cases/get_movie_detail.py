"""Caso de uso US-007: Ver ficha de contenido"""

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader
from src.shared.exceptions import NotFoundException, ValidationException


class GetMovieDetailUseCase:
    """Recupera la ficha completa de una película.

    Los metadatos (sinopsis, género, director, actores, calificación,
    duración) viven en la base de datos, poblados por la sincronización
    desde IMDb. Este caso de uso solo lee de la BD: no llama a servicios
    externos, por lo que la respuesta es rápida y determinista.
    """

    def __init__(self, movie_reader: IMovieReader):
        self._movie_reader = movie_reader

    def execute(self, movie_id: str) -> Movie:
        """
        Recupera la ficha de una película por identificador.

        Args:
            movie_id: Identificador de la película.

        Returns:
            Entidad `Movie` con metadatos e imágenes.

        Raises:
            ValueError: si el identificador está vacío.
            NotFoundException: si la película no existe.
        """
        identifier = (movie_id or "").strip()
        if not identifier:
            raise ValidationException("movie_id no puede estar vacío")

        movie = self._movie_reader.get_by_id(identifier)
        if movie is None:
            raise NotFoundException(f"Película no encontrada: {movie_id}")

        return movie
