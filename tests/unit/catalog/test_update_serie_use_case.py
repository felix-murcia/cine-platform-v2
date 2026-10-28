"""Tests TDD para actualizar series"""
from dataclasses import dataclass
from typing import Optional

from src.catalog.application.use_cases.update_serie import UpdateSerieUseCase
from src.catalog.domain.models import Serie
from src.shared.exceptions import NotFoundException


@dataclass
class SerieUpdatePayload:
    """Payload de entrada parcial para actualizar una serie."""

    name: Optional[str] = None
    year_start: Optional[int] = None
    plot: Optional[str] = None


class FakeSerieReader:
    """Fake repository en memoria para lectura de series."""

    def __init__(self, serie: Optional[Serie] = None):
        self._serie = serie

    def get_by_id(self, serie_id: str):
        return self._serie


class FakeSerieWriter:
    """Fake repository en memoria para escritura de series."""

    def __init__(self):
        self.updated = None

    def save(self, serie: Serie) -> Serie:
        return serie

    def update(self, serie: Serie) -> Serie:
        self.updated = serie
        return serie

    def delete(self, serie_id: str) -> bool:
        return False


class TestUpdateSerieUseCase:
    """Actualizar serie"""

    def test_updates_fields_of_existing_serie(self):
        """RED: Debe aplicar solo los campos enviados y devolver la entidad actualizada"""
        existing = Serie(name="Old Name", year_start=2000, plot="old plot")
        reader = FakeSerieReader(existing)
        writer = FakeSerieWriter()
        use_case = UpdateSerieUseCase(reader, writer)
        payload = SerieUpdatePayload(name="New Name")

        result = use_case.execute("serie-1", payload)

        assert result is existing
        assert writer.updated is existing
        assert result.name == "New Name"
        assert result.year_start == 2000  # campo no enviado se preserva
        assert result.plot == "old plot"

    def test_raises_not_found_when_serie_missing(self):
        """RED: Serie inexistente debe lanzar NotFoundException"""
        reader = FakeSerieReader(None)
        writer = FakeSerieWriter()
        use_case = UpdateSerieUseCase(reader, writer)

        try:
            use_case.execute("missing", SerieUpdatePayload(name="x"))
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException as exc:
            assert exc.entity == "Serie"
            assert exc.entity_id == "missing"

    def test_rejects_empty_serie_id(self):
        """RED: Un identificador vacío no es actualizable"""
        reader = FakeSerieReader(Serie(name="x"))
        writer = FakeSerieWriter()
        use_case = UpdateSerieUseCase(reader, writer)

        try:
            use_case.execute("   ", SerieUpdatePayload(name="x"))
            assert False, "Debe rechazar id vacío"
        except ValueError:
            pass

        assert writer.updated is None
