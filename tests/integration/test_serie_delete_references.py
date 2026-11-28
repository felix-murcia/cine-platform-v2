"""Hallazgo 48: borrar una serie no deja referencias a ella ni a sus episodios."""

import pytest
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.application.use_cases.delete_serie import DeleteSerieUseCase
from src.catalog.domain.models import Episode, Serie
from src.player.adapters.persistence.progress_model import ProgressModel
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)

_REFERENCIAS = (ProgressModel, FavoriteModel, WatchlistItemModel, WatchHistoryModel)
_AJENAS = [("episode", "otro"), ("serie", "otra")]


def _con_referencias(session):
    """Serie con un episodio, con referencias propias y ajenas."""
    repo = SqlAlchemyUnitOfWork(session).series
    serie = repo.save(
        Serie(
            name="X",
            path="/series/x",
            episodes=[
                Episode(season=1, episode_number=1, title="E1", filename="a.mkv")
            ],
        )
    )
    propias = [("episode", str(serie.episodes[0].id)), ("serie", str(serie.id))]
    for media_type, media_id in propias + _AJENAS:
        for modelo in _REFERENCIAS:
            session.add(
                modelo(user_id="u", media_type=media_type, media_id=media_id)
            )
    session.flush()
    return repo, str(serie.id), propias


def _referenciados(session):
    return [
        sorted((r.media_type, r.media_id) for r in session.query(modelo))
        for modelo in _REFERENCIAS
    ]


def test_borrar_serie_elimina_las_referencias_a_ella_y_a_sus_episodios(session):
    repo, serie_id, _ = _con_referencias(session)

    DeleteSerieUseCase(repo).execute(serie_id)

    assert _referenciados(session) == [_AJENAS] * 4


def test_deshacer_el_borrado_conserva_serie_y_referencias(session):
    repo, serie_id, propias = _con_referencias(session)
    punto = session.begin_nested()

    DeleteSerieUseCase(repo).execute(serie_id)
    punto.rollback()

    assert repo.get_by_id(serie_id) is not None
    assert _referenciados(session) == [sorted(propias + _AJENAS)] * 4


def test_sin_purgadores_no_se_borra_la_serie(session):
    repo = PostgresSerieRepository(session, auto_commit=False)
    serie = repo.save(Serie(name="Y"))

    with pytest.raises(RuntimeError, match="purgadores"):
        repo.delete(str(serie.id))

    assert repo.get_by_id(str(serie.id)) is not None


def test_retirar_un_episodio_elimina_solo_sus_referencias(session):
    repo, serie_id, propias = _con_referencias(session)
    serie = repo.get_by_id(serie_id)
    serie.episodes = []

    repo.update(serie)

    assert _referenciados(session) == [sorted(_AJENAS + [propias[1]])] * 4


def test_sin_purgadores_no_se_retiran_episodios(session):
    repo = PostgresSerieRepository(session, auto_commit=False)
    serie = repo.save(
        Serie(
            name="Z",
            episodes=[
                Episode(season=1, episode_number=1, title="E1", filename="z.mkv")
            ],
        )
    )
    serie.episodes = []

    with pytest.raises(RuntimeError, match="purgadores"):
        repo.update(serie)
