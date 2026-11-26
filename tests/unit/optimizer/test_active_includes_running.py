"""A-11: un trabajo 'running' es un trabajo activo y se recupera al arrancar."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from src.optimizer.application.use_cases.cancel_optimization_job import (
    CancelOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.list_active_optimization_jobs import (
    ListActiveOptimizationJobsUseCase,
)
from src.optimizer.domain.models import OptimizationJob


def test_running_aparece_entre_los_activos():
    queue = MagicMock()
    queue.list_jobs.return_value = [OptimizationJob(status="running")]

    assert len(ListActiveOptimizationJobsUseCase(queue).execute()) == 1


def test_running_se_puede_cancelar():
    queue = MagicMock()
    job = OptimizationJob(status="running")
    queue.list_jobs.return_value = [job]

    assert CancelOptimizationJobUseCase(queue).execute() == str(job.id)


def test_el_arranque_recupera_los_trabajos_interrumpidos():
    import server

    with patch.object(server, "torrent_optimizer_service") as servicio:
        with TestClient(server.app):
            pass

    servicio.return_value.recover_interrupted.assert_called_once_with()
