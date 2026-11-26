"""Caso de uso: crear serie"""

from dataclasses import asdict

from src.catalog.domain.models import Episode, Serie
from src.catalog.domain.ports.out.repositories import ISerieWriter
from src.shared.exceptions import ValidationException


class CreateSerieUseCase:
    """Crea una serie con sus episodios."""

    def __init__(self, serie_writer: ISerieWriter):
        self._serie_writer = serie_writer

    def execute(self, payload_dto) -> Serie:
        """
        Crea y persiste una serie con sus episodios.

        Args:
            payload_dto: Objeto con los campos de la serie y una lista
                `episodes` con diccionarios de episodios (name es obligatorio).

        Returns:
            Entidad Serie guardada.

        Raises:
            ValueError: si el nombre está vacío.
        """
        name = (getattr(payload_dto, "name", "") or "").strip()
        if not name:
            raise ValidationException("name no puede estar vacío")

        data = self._payload_data(payload_dto)
        episodes_data = data.pop("episodes", [])
        serie = Serie(**data)
        serie.episodes = [Episode(**entry) for entry in episodes_data]
        return self._serie_writer.save(serie)

    @staticmethod
    def _payload_data(payload_dto):
        dump = getattr(payload_dto, "model_dump", None)
        if callable(dump):
            return dump(exclude_unset=True)
        return asdict(payload_dto)
