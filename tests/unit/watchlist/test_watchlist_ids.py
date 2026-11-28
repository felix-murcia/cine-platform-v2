"""Los identificadores de watchlist son UUID (hallazgo 23, opción A)."""

from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

from src.shared.exceptions import ValidationException
from src.shared.kernel import MediaType
from src.watchlist.adapters.persistence import watchlist_repository as repository
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)
from src.watchlist.application.use_cases.add_favorite import AddFavoriteUseCase
from src.watchlist.application.use_cases.add_to_watchlist import AddToWatchlistUseCase
from src.watchlist.application.use_cases.record_watch_history import (
    RecordWatchHistoryUseCase,
)

USE_CASES = [AddFavoriteUseCase, AddToWatchlistUseCase, RecordWatchHistoryUseCase]
USER = "11111111-1111-1111-1111-111111111111"
MEDIA = "22222222-2222-2222-2222-222222222222"


def _repository():
    repo = MagicMock()
    repo.is_favorite.return_value = False
    repo.is_in_watchlist.return_value = False
    repo.save.side_effect = lambda entity: entity
    return repo


@pytest.mark.parametrize("use_case", USE_CASES)
@pytest.mark.parametrize("user_id, media_id", [("x", MEDIA), (USER, "x")])
def test_rechaza_identificadores_que_no_son_uuid(use_case, user_id, media_id):
    repo = _repository()

    with pytest.raises(ValidationException):
        use_case(repo).execute(user_id, MediaType.MOVIE, media_id)

    repo.save.assert_not_called()


@pytest.mark.parametrize("use_case", USE_CASES)
def test_la_entidad_creada_lleva_uuid(use_case):
    user_id, media_id = uuid4(), uuid4()

    entity = use_case(_repository()).execute(
        str(user_id), MediaType.MOVIE, str(media_id)
    )

    assert (entity.user_id, entity.media_id) == (user_id, media_id)


@pytest.mark.parametrize(
    "model_class, mapper",
    [
        (FavoriteModel, repository._favorite_model_to_domain),
        (WatchlistItemModel, repository._watchlist_item_model_to_domain),
        (WatchHistoryModel, repository._watch_history_model_to_domain),
    ],
)
def test_el_repositorio_devuelve_uuid(model_class, mapper):
    model = model_class(
        id=str(uuid4()),
        user_id=str(uuid4()),
        media_type="movie",
        media_id=str(uuid4()),
    )

    entity = mapper(model)

    assert all(
        isinstance(value, UUID)
        for value in (entity.id, entity.user_id, entity.media_id)
    )
