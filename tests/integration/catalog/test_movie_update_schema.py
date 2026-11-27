"""Tests TDD del esquema de actualización de películas (R-31).

`MovieUpdate` solo debe aceptar campos de catálogo editables. Los campos de
infraestructura (`path`, `filename`, `codec`, `resolution`, `is_optimized`,
`optimized_profile`) los gestiona el sistema y no se pueden cambiar por API.
"""
import pytest
from pydantic import ValidationError

from src.catalog.adapters.incoming.schemas import MovieUpdate


INFRASTRUCTURE_FIELDS = [
    ("path", "/media/other.mkv"),
    ("filename", "other.mkv"),
    ("codec", "hevc"),
    ("resolution", "2160p"),
    ("is_optimized", True),
    ("optimized_profile", "aggressive"),
]


class TestMovieUpdateRechazaInfraestructura:
    """R-31: los campos de infraestructura no son actualizables por API."""

    @pytest.mark.parametrize("field,value", INFRASTRUCTURE_FIELDS)
    def test_rechaza_campo_de_infraestructura(self, field, value):
        """RED: enviar un campo de infraestructura es un error de validación."""
        with pytest.raises(ValidationError):
            MovieUpdate(**{field: value})

    def test_acepta_campos_de_catalogo(self):
        """RED: los campos editables siguen aceptándose."""
        payload = MovieUpdate(title="Dune", year=2021, runtime=155)

        assert payload.title == "Dune"
        assert payload.runtime == 155

    def test_acepta_payload_parcial_vacio(self):
        """RED: sin campos enviados el esquema sigue siendo válido."""
        payload = MovieUpdate()

        assert payload.model_dump(exclude_unset=True) == {}
