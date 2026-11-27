"""Contrato de los métodos update_* de Movie y Serie.

El mapeador de metadatos los invoca por nombre.
"""

import pytest

from src.catalog.domain.models import Movie, Serie

_INT = {"year", "year_start", "year_end", "duration", "size", "runtime"}
_INT |= {"metascore", "popularity_rank", "total_seasons"}
_FLOAT = {"imdb_rating"}
_BOOL = {"is_optimized", "omdb_enriched"}
_TEXT_DEFAULTS = {"title": "", "name": "", "path": "", "filename": ""}
_TEXT_DEFAULTS["metadata_source"] = "local"


def _fields(entity):
    return [
        (entity, name.removeprefix("update_"))
        for name in vars(entity)
        if name.startswith("update_") and name != "update_episodes"
    ]


@pytest.mark.parametrize(("entity", "field"), _fields(Movie) + _fields(Serie))
def test_update_asigna_convirtiendo_el_tipo(entity, field):
    target = entity()
    if field in _INT:
        value, expected = "7", 7
    elif field in _FLOAT:
        value, expected = "7.5", 7.5
    elif field in _BOOL:
        value, expected = 1, True
    else:
        value, expected = "dato", "dato"

    getattr(target, f"update_{field}")(value)

    assert getattr(target, field) == expected


@pytest.mark.parametrize(("entity", "field"), _fields(Movie) + _fields(Serie))
def test_update_sin_valor_deja_el_vacio_del_campo(entity, field):
    target = entity()
    expected = _TEXT_DEFAULTS.get(field, False if field in _BOOL else None)

    getattr(target, f"update_{field}")(None)

    assert getattr(target, field) == expected
