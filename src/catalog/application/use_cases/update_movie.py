"""Caso de uso: actualizar película"""

from dataclasses import asdict

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader, IMovieWriter
from src.shared.exceptions import NotFoundException, ValidationException


class UpdateMovieUseCase:
    """Actualiza una película existente aplicando solo los campos enviados.

    Un campo enviado como `null` borra el valor cuando es opcional (R-32). Los
    campos que no admiten `null` se ignoran para no dejar la entidad inválida.
    """

    NON_NULLABLE_FIELDS = frozenset({"title", "metadata_source"})

    def __init__(self, movie_reader: IMovieReader, movie_writer: IMovieWriter):
        self._movie_reader = movie_reader
        self._movie_writer = movie_writer

    def execute(self, movie_id: str, payload_dto) -> Movie:
        """
        Actualiza una película por identificador.

        Args:
            movie_id: Identificador de la película.
            payload_dto: Payload parcial con los campos a modificar.

        Returns:
            Entidad Movie actualizada.

        Raises:
            ValueError: si el identificador está vacío.
            NotFoundException: si la película no existe.
        """
        identifier = (movie_id or "").strip()
        if not identifier:
            raise ValidationException("movie_id no puede estar vacío")

        movie = self._movie_reader.get_by_id(identifier)
        if movie is None:
            raise NotFoundException("Movie", identifier)

        for field_name, value in self._payload_data(payload_dto).items():
            if value is None and field_name in self.NON_NULLABLE_FIELDS:
                continue
            setter = getattr(movie, f"update_{field_name}", None)
            if setter is None:
                raise ValidationException(f"Campo no actualizable: {field_name}")
            setter(value)

        return self._movie_writer.update(movie)

    @staticmethod
    def _payload_data(payload_dto):
        """Devuelve solo los campos enviados.

        Con DTOs Pydantic se usan los campos realmente fijados, para distinguir
        "no enviado" de "enviado como null". Con dataclasses se mantiene el
        comportamiento histórico: los `None` se consideran no enviados.
        """
        dump = getattr(payload_dto, "model_dump", None)
        if callable(dump):
            return dump(exclude_unset=True)
        return {
            name: value
            for name, value in asdict(payload_dto).items()
            if value is not None
        }
