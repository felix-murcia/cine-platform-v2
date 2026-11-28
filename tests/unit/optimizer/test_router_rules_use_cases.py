from unittest.mock import Mock

import pytest

from src.optimizer.application.use_cases.cancel_optimization import (
    CancelOptimizationUseCase,
)
from src.optimizer.application.use_cases.estimate_media_optimization import (
    EstimateMediaOptimizationUseCase,
)
from src.optimizer.application.use_cases.launch_optimization import (
    LaunchOptimizationUseCase,
)
from src.optimizer.application.use_cases.retry_optimization_job import (
    RetryOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.shared.exceptions import NotFoundException, ValidationException


def _queue(status=None):
    queue = Mock()
    queue.get_status.return_value = (
        None if status is None else OptimizationJob(id="j", status=status)
    )
    return queue


def test_cancelar_distingue_inexistente_de_no_cancelable():
    canceller = Mock()
    canceller.cancel_optimization.return_value = False

    with pytest.raises(NotFoundException):
        CancelOptimizationUseCase(_queue(), canceller).execute("j")
    with pytest.raises(ValidationException, match="estado 'completed'"):
        CancelOptimizationUseCase(_queue("completed"), canceller).execute("j")

    canceller.cancel_optimization.return_value = True
    CancelOptimizationUseCase(_queue(), canceller).execute("j")


def test_reintentar_solo_en_estados_procesables():
    starter = Mock()

    with pytest.raises(NotFoundException):
        RetryOptimizationJobUseCase(_queue(), starter).execute("j")
    result = RetryOptimizationJobUseCase(_queue("running"), starter).execute("j")
    assert result["status"] == "running"
    starter.assert_not_called()

    RetryOptimizationJobUseCase(_queue("failed"), starter).execute("j")
    starter.return_value.start_optimization.assert_called_once_with("j")


def test_lanzar_conserva_el_trabajo_si_el_arranque_falla(caplog):
    job = OptimizationJob(id="j", status="queued")
    queue = Mock()
    queue.enqueue.return_value = job

    result = LaunchOptimizationUseCase(queue, Mock(side_effect=RuntimeError)).execute(
        movie_id="3d4a9211-b6b7-5762-87fc-5426f3662be5"
    )

    assert result is job
    assert "No se pudo iniciar" in caplog.text


def test_estimar_resuelve_la_ruta_de_la_pelicula():
    movies, estimator = Mock(), Mock()
    movies.get_by_id.return_value = Mock(path="/p.mp4")
    use_case = EstimateMediaOptimizationUseCase(movies, estimator)

    assert use_case.execute(None, "m", "fast") == (
        estimator.execute.return_value,
        "/p.mp4",
    )
    estimator.execute.assert_called_once_with(file_path="/p.mp4", profile="fast")
    assert use_case.execute("/f.mp4", "m", "fast")[1] == "/f.mp4"

    movies.get_by_id.return_value = None
    assert use_case.execute(None, "m", "fast") is None
