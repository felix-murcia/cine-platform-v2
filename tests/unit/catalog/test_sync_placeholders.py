"""Los «N/A» de IMDb no se guardan y las series nuevas conservan el género."""

from unittest.mock import AsyncMock

import pytest

from src.catalog.application.use_cases.sync_catalog import SyncResult
from tests.unit.catalog.test_movie_sync_processor import (
    _make_processor as make_movie_processor,
)
from tests.unit.catalog.test_serie_sync_processor import _make_processor


async def _serie_guardada(**metadata):
    provider = AsyncMock()
    provider.fetch_metadata.return_value = {
        "Poster": "N/A",
        "imdbID": "tt1",
        "Plot": "N/A",
        "Actors": "N/A",
        "Genre": "N/A",
        **metadata,
    }
    processor, dobles = _make_processor(metadata_provider=provider)
    await processor.sync_single_serie(
        "Serie", ["/s/Serie/S01/Serie-S01E01.mp4"], SyncResult()
    )
    return dobles["serie_writer"].save.call_args.args[0]


@pytest.mark.asyncio
async def test_la_serie_nueva_guarda_el_genero():
    assert (await _serie_guardada(Genre="Drama")).genre == "Drama"


@pytest.mark.asyncio
async def test_la_serie_nueva_no_guarda_na():
    serie = await _serie_guardada()

    assert (serie.plot, serie.actors, serie.genre) == (None, None, None)
    assert (serie.poster, serie.thumbnail) == (None, None)


@pytest.mark.asyncio
async def test_la_pelicula_sin_genero_usa_la_carpeta_y_no_guarda_na():
    provider = AsyncMock()
    keys = ("Plot", "Genre", "Director", "Actors", "Language", "Country")
    keys += ("Awards", "BoxOffice", "Production", "Poster", "Trailer")
    provider.fetch_metadata.return_value = dict.fromkeys(keys, "N/A") | {
        "imdbID": "tt1"
    }
    processor, mocks = make_movie_processor(metadata_provider=provider)

    await processor.sync_single_movie("/m/action/Dune (2021).mp4", SyncResult())

    movie = mocks["movie_writer"].save.call_args.args[0]
    assert movie.genre == "action"
    assert (movie.plot, movie.director, movie.awards) == (None, None, None)
    assert (movie.thumbnail, movie.production) == (None, None)
