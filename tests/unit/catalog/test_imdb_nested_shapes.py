"""Respuesta anidada de IMDb GraphQL."""

import pytest
from src.catalog.adapters.outgoing.imdb_client import _GRAPHQL_QUERY
from src.catalog.adapters.outgoing.imdb_format import to_omdb_format


def test_campos_anidados_se_traducen_a_texto():
    raw = {
        "genres": {"genres": [{"text": "Crime"}, {"text": "Drama"}]},
        "spokenLanguages": {"spokenLanguages": [{"text": "English"}]},
        "countriesOfOrigin": {"countries": [{"text": "United States"}]},
    }

    resultado = to_omdb_format(raw, "tt1")

    assert resultado["Genre"] == "Crime, Drama"
    assert resultado["Language"] == "English"
    assert resultado["Country"] == "United States"


@pytest.mark.parametrize(
    "campo",
    [
        "releaseYear { year endYear }",
        "titleType { text }",
        "releaseDate { day month year }",
        "spokenLanguages { spokenLanguages { text } }",
        "countriesOfOrigin { countries { text } }",
        "certificate { rating }",
        "writers: credits(",
        "metacritic { metascore { score } }",
        "lifetimeGross(boxOfficeArea: WORLDWIDE) { total { amount currency } }",
        "prestigiousAwardSummary { nominations wins }",
    ],
)
def test_la_consulta_pide_lo_que_se_traduce(campo):
    assert campo in _GRAPHQL_QUERY
