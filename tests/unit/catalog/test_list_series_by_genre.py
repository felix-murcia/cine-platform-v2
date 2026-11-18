"""Tests unitarios para ListSeriesByGenreUseCase."""

from unittest.mock import Mock

from src.catalog.application.use_cases.list_series_by_genre import (
    ListSeriesByGenreUseCase,
)
from src.catalog.domain.models import Serie


def _serie(nombre, genero):
    s = Mock(spec=Serie)
    s.name = nombre
    s.genre = genero
    return s


class TestListSeriesByGenreUseCase:
    def test_agrupa_series_por_genero(self):
        reader = Mock()
        reader.list_all.return_value = [
            _serie("Serie A", "Acción"),
            _serie("Serie B", "Comedia"),
            _serie("Serie C", "Acción"),
        ]
        uc = ListSeriesByGenreUseCase(reader)
        resultado = uc.execute()
        assert set(resultado.keys()) == {"Acción", "Comedia"}
        assert len(resultado["Acción"]) == 2
        assert len(resultado["Comedia"]) == 1

    def test_series_sin_genero_van_a_sin_categoria(self):
        reader = Mock()
        reader.list_all.return_value = [_serie("Serie X", None), _serie("Serie Y", "")]
        uc = ListSeriesByGenreUseCase(reader)
        resultado = uc.execute()
        assert "Sin categoría" in resultado
        assert len(resultado["Sin categoría"]) == 2

    def test_lista_vacia_devuelve_diccionario_vacio(self):
        reader = Mock()
        reader.list_all.return_value = []
        uc = ListSeriesByGenreUseCase(reader)
        assert uc.execute() == {}
