"""Los repositorios devuelven UUID (hallazgo 23, opción A)."""

from uuid import UUID, uuid4

import pytest

from src.catalog.adapters.persistence import movie_repository, serie_repository
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.serie_model import EpisodeModel, SerieModel
from src.optimizer.adapters.persistence import optimizer_repository
from src.optimizer.adapters.persistence.optimization_job_model import (
    OptimizationJobModel,
)
from src.user.adapters.persistence import user_repository
from src.user.adapters.persistence.user_model import UserModel

CASES = [
    (movie_repository._model_to_domain, MovieModel, {}, ("id",)),
    (serie_repository._serie_model_to_domain, SerieModel, {}, ("id",)),
    (serie_repository._episode_model_to_domain, EpisodeModel, {}, ("id", "serie_id")),
    (
        optimizer_repository._job_model_to_domain,
        OptimizationJobModel,
        {},
        ("id", "movie_id"),
    ),
    (user_repository._user_model_to_domain, UserModel, {"role": "user"}, ("id",)),
]


@pytest.mark.parametrize("mapper, model_class, extra, fields", CASES)
def test_el_repositorio_devuelve_uuid(mapper, model_class, extra, fields):
    ids = {field: str(uuid4()) for field in fields}

    entity = mapper(model_class(**ids, **extra))

    assert {f: getattr(entity, f) for f in fields} == {
        f: UUID(value) for f, value in ids.items()
    }
