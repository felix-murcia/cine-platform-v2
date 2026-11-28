"""Hallazgo 39: una cancelación entre la comprobación y el arranque se respeta."""

import copy
from unittest.mock import MagicMock

import pytest
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)
from src.optimizer.application.use_cases.process_optimization_job import (
    ProcessOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.shared.exceptions import NotFoundException


@pytest.mark.parametrize("estado", ["cancelled", "completed"])
def test_procesar_no_relanza_un_trabajo_que_cambio_tras_la_comprobacion(estado):
    job = OptimizationJob(status=estado, profile="p", input_path="/in.mkv")
    leido_antes = copy.copy(job)
    leido_antes.status = "queued"
    lecturas = iter([leido_antes])
    queue = MagicMock()
    queue.get_status.side_effect = lambda _id: next(lecturas, copy.copy(job))
    queue.update_job.side_effect = lambda new: job.__dict__.update(new.__dict__)
    queue.list_active.return_value = []
    library = MagicMock()
    library.destination.return_value = "/lib/out.mp4"
    library.exists.return_value = False
    runner = MagicMock()
    service = TorrentOptimizerService(
        queue, MagicMock(), MagicMock(), library, lambda p: [], MagicMock(), runner
    )

    ProcessOptimizationJobUseCase(queue, service).execute("j")

    assert job.status == estado
    runner.run.assert_not_called()


def test_procesar_un_trabajo_borrado_tras_la_comprobacion_es_no_encontrado():
    """Hallazgo 55."""
    lecturas = iter([OptimizationJob(status="queued", profile="p")])
    queue = MagicMock()
    queue.get_status.side_effect = lambda _id: next(lecturas, None)
    service = TorrentOptimizerService(
        queue, MagicMock(), MagicMock(), MagicMock(), lambda p: [], MagicMock(), MagicMock()
    )

    with pytest.raises(NotFoundException):
        ProcessOptimizationJobUseCase(queue, service).execute("j")
