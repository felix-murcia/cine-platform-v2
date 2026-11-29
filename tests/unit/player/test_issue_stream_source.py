"""Emisión del acceso firmado a un medio (H-01, ADR-018)."""

from types import SimpleNamespace as NS
from unittest.mock import Mock
from uuid import UUID

import pytest
from src.player.application.use_cases.issue_stream_source import (
    IssueStreamSourceUseCase,
)


SERIE = UUID("44444444-4444-4444-4444-444444444444")


def _use_case(movie=None, episode=None, serie=None):
    uow = Mock()
    uow.movies.get_by_id.return_value = movie
    uow.series.get_episode_by_id.return_value = episode
    uow.series.get_by_id.return_value = serie
    tokens = Mock()
    tokens.sign.return_value = "tok"
    return IssueStreamSourceUseCase(uow, tokens), tokens


def test_pelicula():
    use_case, tokens = _use_case(movie=NS(title="Solaris", has_poster=True))

    source = use_case.execute("u1", "movie", "m1")

    assert (source.title, source.poster_owner, source.token) == (
        "Solaris",
        "movies/m1",
        "tok",
    )
    assert source.expires_at.tzinfo is not None
    tokens.sign.assert_called_once_with(user_id="u1", media_id="m1", media_type="movie")


@pytest.mark.parametrize(
    "serie,title,owner",
    [
        (NS(name="Dark", has_poster=True), "Dark · Piloto", f"series/{SERIE}"),
        (NS(name="Dark", has_poster=False), "Dark · Piloto", None),
        (None, "Piloto", None),
    ],
)
def test_episodio_toma_titulo_y_poster_de_la_serie(serie, title, owner):
    use_case, _ = _use_case(episode=NS(title="Piloto", serie_id=SERIE), serie=serie)

    source = use_case.execute("u1", "episode", "e1")

    assert (source.title, source.poster_owner) == (title, owner)
    use_case._uow.series.get_by_id.assert_called_once_with(str(SERIE))


@pytest.mark.parametrize("media_type", ["movie", "episode"])
def test_no_firma_para_medios_inexistentes(media_type):
    use_case, tokens = _use_case()

    assert use_case.execute("u1", media_type, "x") is None
    tokens.sign.assert_not_called()
