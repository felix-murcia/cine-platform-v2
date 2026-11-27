"""Una sola política transaccional y repositorios bajo demanda (H-06, H-07)."""

from unittest.mock import MagicMock

import pytest
from src.optimizer.adapters.persistence.download_trace_repository import (
    PostgresDownloadTraceRepository,
)
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.bootstrap.unit_of_work import (
    SqlAlchemyUnitOfWork,
)


@pytest.mark.parametrize(
    "repository",
    [
        PostgresMovieRepository,
        PostgresSerieRepository,
        PostgresDownloadTraceRepository,
    ],
)
def test_un_repositorio_no_confirma_salvo_que_se_pida(repository):
    session = MagicMock()

    repository(session)._persist()

    session.commit.assert_not_called()


def test_el_uow_crea_cada_repositorio_al_usarlo():
    uow = SqlAlchemyUnitOfWork(MagicMock())
    assert "movies" not in vars(uow)

    assert uow.movies is uow.movies
    assert "movies" in vars(uow)
    assert "users" not in vars(uow)
