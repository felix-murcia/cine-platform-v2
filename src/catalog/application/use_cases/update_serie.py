"""Caso de uso: actualizar serie"""

from dataclasses import asdict

from src.catalog.domain.models import Serie
from src.catalog.domain.ports.out.repositories import ISerieReader, ISerieWriter
from src.shared.exceptions import NotFoundException, ValidationException


class UpdateSerieUseCase:
    """Actualiza una serie existente aplicando solo los campos enviados."""

    def __init__(self, serie_reader: ISerieReader, serie_writer: ISerieWriter):
        self._serie_reader = serie_reader
        self._serie_writer = serie_writer

    def execute(self, serie_id: str, payload_dto) -> Serie:
        """
        Actualiza una serie por identificador.

        Args:
            serie_id: Identificador de la serie.
            payload_dto: Payload parcial con los campos a modificar.

        Returns:
            Entidad Serie actualizada.

        Raises:
            ValueError: si el identificador está vacío.
            NotFoundException: si la serie no existe.
        """
        identifier = (serie_id or "").strip()
        if not identifier:
            raise ValidationException("serie_id no puede estar vacío")

        serie = self._serie_reader.get_by_id(identifier)
        if serie is None:
            raise NotFoundException("Serie", identifier)

        for field_name, value in self._payload_data(payload_dto).items():
            if value is None:
                continue
            setter = getattr(serie, f"update_{field_name}", None)
            if setter is None:
                raise ValidationException(f"Campo no actualizable: {field_name}")
            setter(value)

        return self._serie_writer.update(serie)

    @staticmethod
    def _payload_data(payload_dto):
        dump = getattr(payload_dto, "model_dump", None)
        if callable(dump):
            return dump(exclude_unset=True)
        return asdict(payload_dto)
