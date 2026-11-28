"""Los identificadores de optimizer son UUID (hallazgo 23, opción A)."""

from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from src.optimizer.application.use_cases.create_optimization_job import (
    CreateOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.start_optimization_torrent import (
    StartOptimizationTorrentUseCase,
)
from src.shared.exceptions import ValidationException

CALLS = [
    lambda port, movie_id: CreateOptimizationJobUseCase(port).execute(
        movie_id, "queued", "balanced"
    ),
    lambda port, movie_id: StartOptimizationTorrentUseCase(port).execute(
        movie_id=movie_id
    ),
]


@pytest.mark.parametrize("call", CALLS)
def test_rechaza_movie_id_que_no_es_uuid(call):
    port = MagicMock()

    with pytest.raises(ValidationException, match="movie_id"):
        call(port, "x")

    assert port.method_calls == []


@pytest.mark.parametrize("call", CALLS)
def test_el_trabajo_lleva_uuid(call):
    port, movie_id = MagicMock(), uuid4()

    call(port, str(movie_id))

    job = port.method_calls[0].args[0]
    assert job.movie_id == movie_id
