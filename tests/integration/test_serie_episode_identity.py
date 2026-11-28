"""C-09: actualizar una serie conserva el id de sus episodios."""

from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.domain.models import Episode, Serie


def _episodio(numero: int, filename: str, **extra) -> Episode:
    return Episode(
        season=1,
        episode_number=numero,
        title=f"E{numero}",
        path=f"/series/x/{filename}",
        filename=filename,
        **extra,
    )


def _serie_guardada(repo, *episodios) -> Serie:
    return repo.save(Serie(name="X", path="/series/x", episodes=list(episodios)))


def _ids(serie: Serie) -> dict[str, str]:
    return {e.filename: e.id for e in serie.episodes}


def _repo(session) -> PostgresSerieRepository:
    return SqlAlchemyUnitOfWork(session).series


def test_update_conserva_los_id(session):
    repo = _repo(session)
    serie = _serie_guardada(repo, _episodio(1, "a.mkv"), _episodio(2, "b.mkv"))
    antes = _ids(serie)

    serie.episodes = [
        _episodio(1, "a.mkv", plot="nuevo"),
        _episodio(2, "b.mkv"),
    ]
    despues = repo.update(serie)

    assert _ids(despues) == antes
    assert {e.plot for e in despues.episodes} == {"nuevo", None}


def test_fichero_sustituido_conserva_el_id_por_temporada_y_numero(session):
    repo = _repo(session)
    serie = _serie_guardada(repo, _episodio(1, "a.avi"))
    antes = serie.episodes[0].id

    serie.episodes = [_episodio(1, "a.mkv")]
    despues = repo.update(serie)

    assert _ids(despues) == {"a.mkv": antes}


def test_alta_y_baja_no_afectan_a_los_demas(session):
    repo = _repo(session)
    serie = _serie_guardada(repo, _episodio(1, "a.mkv"), _episodio(2, "b.mkv"))
    antes = _ids(serie)

    serie.episodes = [_episodio(2, "b.mkv"), _episodio(3, "c.mkv")]
    despues = _ids(repo.update(serie))

    assert despues["b.mkv"] == antes["b.mkv"]
    assert set(despues) == {"b.mkv", "c.mkv"}
    assert despues["c.mkv"] not in antes.values()
