"""Años de series en forma de rango."""

from unittest.mock import AsyncMock

import pytest
from src.catalog.application.services.imdb_metadata_mapper import ImdbMetadataMapper
from src.catalog.application.use_cases.sync_catalog import SyncResult
from src.catalog.domain.models import Serie

from tests.unit.catalog.test_serie_sync_processor import _make_processor

ANIOS = [
    ("2008", (2008, None)),
    ("2008–2013", (2008, 2013)),
    ("2008–", (2008, None)),
    ("2008-2013", (2008, 2013)),
    ("N/A", (None, None)),
    (None, (None, None)),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(("year", "esperado"), ANIOS)
async def test_serie_nueva_admite_rangos_de_anios(year, esperado):
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = {
        "Year": year,
        "Poster": None,
        "imdbID": "tt1",
        "Plot": None,
        "Actors": None,
    }
    processor, dobles = _make_processor(metadata_provider=metadata)

    await processor.sync_single_serie("Serie", ["/s/Serie/S01/Serie-S01E01.mp4"], SyncResult())

    guardada = dobles["serie_writer"].save.call_args.args[0]
    assert (guardada.year_start, guardada.year_end) == esperado


def test_el_backfill_completa_el_anio_final():
    serie = Serie(name="Serie")

    ImdbMetadataMapper.apply_imdb_serie(serie, {"Year": "2008–2013"})

    assert (serie.year_start, serie.year_end) == (2008, 2013)
