"""A-09: un trabajo solo termina 'completed' si el archivo llega a su destino."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from adapters.outgoing.services import torrent_optimizer_service as module
from src.optimizer.domain.models import OptimizationJob


class _Cola:
    def __init__(self, job):
        self.job = job

    def get_status(self, job_id):
        return self.job

    def update_job(self, job):
        self.job = job
        return True


def _monitorizar(job):
    cliente = MagicMock()
    cliente.get_status.return_value = {"status": "completed", "progress": 100}
    servicio = module.TorrentOptimizerService(queue=_Cola(job), api=MagicMock())
    with patch.object(module, "FFmpegAPIClient", return_value=cliente):
        servicio._monitor_optimization("job")
    return job


def test_falla_si_no_se_puede_mover(tmp_path: Path):
    job = OptimizationJob(
        status="running", api_process_id="p1", output_path=str(tmp_path / "no.mp4")
    )

    _monitorizar(job)

    assert job.status == "failed"
    assert "biblioteca" in job.error_message


def test_no_codifica_si_el_destino_ya_existe(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module, "MOVIES_FOLDER", str(tmp_path))
    (tmp_path / "Peli-(2000)-optimized.mp4").write_bytes(b"biblioteca")
    origen = tmp_path / "origen.mkv"
    origen.write_bytes(b"v")
    job = OptimizationJob(input_path=str(origen), output_path="Peli (2000)")
    api = MagicMock()
    servicio = module.TorrentOptimizerService(queue=_Cola(job), api=api)

    with patch.object(module.threading, "Thread") as hilo:
        servicio.start_optimization("job")

    assert job.status == "failed"
    assert "ya existe" in job.error_message
    hilo.assert_not_called()
