"""Caso de uso: eliminar serie."""

from src.catalog.domain.ports.out.repositories import ISerieWriter
from src.shared.exceptions import NotFoundException


class DeleteSerieUseCase:
    def __init__(self, serie_writer: ISerieWriter):
        self._serie_writer = serie_writer

    def execute(self, serie_id: str) -> None:
        if not self._serie_writer.delete(serie_id):
            raise NotFoundException("Serie", serie_id)
