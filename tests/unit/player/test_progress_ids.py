"""Los identificadores del progreso son UUID (hallazgo 23, opción A)."""

from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

from src.player.adapters.persistence.progress_model import ProgressModel
from src.player.adapters.persistence.progress_repository import (
    _progress_model_to_domain,
)
from src.player.application.use_cases.track_progress import TrackProgressUseCase
from src.shared.exceptions import ValidationException
from src.shared.kernel import MediaType


def test_el_repositorio_devuelve_uuid():
    ids = {k: str(uuid4()) for k in ("id", "user_id", "media_id")}

    progress = _progress_model_to_domain(ProgressModel(media_type="movie", **ids))

    assert {k: getattr(progress, k) for k in ids} == {
        k: UUID(v) for k, v in ids.items()
    }


@pytest.mark.parametrize("field", ["user_id", "media_id"])
def test_rechaza_identificadores_que_no_son_uuid(field):
    ids = {"user_id": str(uuid4()), "media_id": str(uuid4()), field: "x"}
    repo = MagicMock()

    with pytest.raises(ValidationException, match=field):
        TrackProgressUseCase(repo).execute(
            media_type=MediaType.MOVIE, position=1, duration=10, **ids
        )

    repo.save.assert_not_called()
