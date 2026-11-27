"""Los puertos de metadatos y pósters describen el contrato que se usa."""

import inspect

import pytest

from src.catalog.adapters.outgoing.imdb_client import IMDBMetadataAdapter
from src.catalog.adapters.outgoing.poster_service import PosterServiceAdapter
from src.catalog.domain.ports.out.services import IMetadataProvider, IPosterService


@pytest.mark.parametrize(
    ("puerto", "adaptador", "metodo"),
    [
        (IMetadataProvider, IMDBMetadataAdapter, "fetch_metadata"),
        (IPosterService, PosterServiceAdapter, "download_and_convert_to_avif"),
    ],
)
def test_el_puerto_coincide_con_el_adaptador(puerto, adaptador, metodo):
    declarado, real = getattr(puerto, metodo), getattr(adaptador, metodo)

    assert inspect.iscoroutinefunction(declarado)
    assert list(inspect.signature(declarado).parameters) == list(
        inspect.signature(real).parameters
    )
