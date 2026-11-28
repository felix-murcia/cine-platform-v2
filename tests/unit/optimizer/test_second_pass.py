"""Hallazgos 9, 13, 14, 16 y 31 de la segunda pasada."""

import copy
import inspect
from unittest.mock import MagicMock

import pytest
from src.optimizer.adapters.outgoing.ffmpeg_api_client import FFmpegAPIClient
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.application.services import monitor_optimization
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)
from src.optimizer.application.use_cases.get_optimizer_status import (
    GetOptimizerStatusUseCase,
)
from src.optimizer.application.use_cases.resume_optimization_job import (
    ResumeOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.shared.exceptions import ValidationException


def _service(queue, files=None):
    files = files or MagicMock()
    library = MagicMock()
    library.destination.return_value = "/lib/out.mp4"
    library.exists.return_value = False
    runner = MagicMock()
    service = TorrentOptimizerService(
        queue, MagicMock(), files, library, lambda p: [], MagicMock(), runner
    )
    return service, runner


def _queue(job):
    queue = MagicMock()
    queue.get_status.side_effect = lambda _id: copy.copy(job)
    queue.update_job.side_effect = lambda new: job.__dict__.update(new.__dict__)
    queue.list_active.return_value = []
    return queue


def test_reanudar_no_pisa_un_arranque_que_gano_la_carrera():
    job = OptimizationJob(status="started", profile="p", input_path="/in.mkv")
    queue = _queue(job)
    stale = copy.copy(job)
    stale.status = "cancelled"
    reads = iter([stale])
    queue.get_status.side_effect = lambda _id: next(reads, copy.copy(job))
    service, runner = _service(queue)

    with pytest.raises(ValidationException):
        ResumeOptimizationJobUseCase(queue, service).execute("j")

    assert job.status == "started"
    runner.run.assert_not_called()


def test_un_fallido_sin_entrada_sigue_fallido_y_explica_por_que():
    job = OptimizationJob(status="failed", profile="p", filename="x")
    files = MagicMock()
    files.is_file.return_value = False
    files.find_by_name.return_value = None
    service, _ = _service(_queue(job), files)

    service.start_optimization("j")

    assert job.status == "failed"
    assert "entrada" in job.error_message


def _videos(tmp_path, *relative):
    for name in relative:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"x")
    return FilesystemInputFiles([str(tmp_path)], allowed_bases=[str(tmp_path)])


def test_el_nombre_exacto_gana_a_la_coincidencia_parcial(tmp_path):
    files = _videos(tmp_path, "a/Alien 3.mkv", "b/Alien.mkv")

    assert files.find_by_name("alien") == str(tmp_path / "b/Alien.mkv")


def test_varias_coincidencias_parciales_no_eligen_ninguna(tmp_path):
    files = _videos(tmp_path, "a/Alien 3.mkv", "b/Aliens.mkv")

    assert files.find_by_name("alien") is None


def test_el_monitor_espera_al_menos_lo_que_admite_el_motor():
    admitted = inspect.signature(FFmpegAPIClient).parameters["timeout"].default

    assert admitted < monitor_optimization.PROCESS_ID_TIMEOUT


def test_un_trabajo_en_marcha_cuenta_como_activo():
    queue = MagicMock()
    queue.list_jobs.return_value = [OptimizationJob(status="running")]

    assert GetOptimizerStatusUseCase(queue, MagicMock()).execute()["queued_jobs"] == 1


def test_reanudar_sin_entrada_queda_fallido_y_no_dice_que_arranco():
    job = OptimizationJob(status="cancelled", profile="p", filename="x")
    files = MagicMock()
    files.is_file.return_value = False
    files.find_by_name.return_value = None
    queue = _queue(job)
    service, _ = _service(queue, files)

    result = ResumeOptimizationJobUseCase(queue, service).execute("j")

    assert result["status"] == "failed"
    assert "entrada" in result["message"]
