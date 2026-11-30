"""«Solo en español» significa español de España, como en el legacy (hallazgo 112)."""

import pytest
from src.search.domain.models import SearchResult


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Dune.2021.SPANISH.1080p", True),
        ("Dune [Castellano] 4K", True),
        ("Dune 2021 [ESP]", True),
        ("Dune audio español", True),
        ("Dune ES-ES", True),
        ("Dune.2021.SPANISH.LATINO", False),
        ("Dune Latin Spanish", False),
        ("Dune [Spanish] ES-MX", False),
        ("Dune Latino", False),
        ("Dune.2021.1080p", False),
        ("Dune ENGLISH", False),
    ],
)
def test_marca_el_espanol_de_espana(title, expected):
    result = SearchResult(guid="g", title=title, indexer="i")

    assert result.is_spain_spanish is expected
    assert result.to_dict()["is_spain_spanish"] is expected
