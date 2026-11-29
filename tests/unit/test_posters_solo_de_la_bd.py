"""La búsqueda y el stream solo publican pósters propios (hallazgo 98)."""

from uuid import UUID

import pytest
from src.bootstrap.search import _movie_to_result, _serie_to_result
from src.catalog.domain.models import Movie, Serie

ID = UUID("44444444-4444-4444-4444-444444444444")
URL = "https://externo.example/p.jpg"


@pytest.mark.parametrize("guardado", [True, False])
def test_la_busqueda_no_publica_urls_externas(guardado):
    pelicula = Movie(id=ID, thumbnail=URL, poster_omitted=guardado)
    serie = Serie(id=ID, thumbnail=URL, has_poster=guardado)

    miniaturas = (
        _movie_to_result(pelicula)["thumbnail"],
        _serie_to_result(serie)["thumbnail"],
    )

    assert miniaturas == (
        (
            f"/api/v1/catalog/movies/{ID}/poster",
            f"/api/v1/catalog/series/{ID}/poster",
        )
        if guardado
        else (None, None)
    )
