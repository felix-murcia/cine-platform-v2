"""A-09: un trabajo solo termina 'completed' si el archivo llega a su destino."""

from pathlib import Path
from unittest.mock import MagicMock

from src.optimizer.adapters.outgoing.optimized_library import FilesystemOptimizedLibrary
from src.optimizer.domain.models import OptimizationJob
from tests.support.optimizer_service import build_service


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
    servicio = build_service(_Cola(job), monitor_client=lambda: cliente)
    servicio._monitor.run("job")
    return job


def test_falla_si_no_se_puede_mover(tmp_path: Path):
    job = OptimizationJob(
        status="running", api_process_id="p1", output_path=str(tmp_path / "no.mp4")
    )

    _monitorizar(job)

    assert job.status == "failed"
    assert "biblioteca" in job.error_message


def test_no_codifica_si_el_destino_ya_existe(tmp_path: Path):
    (tmp_path / "Peli-(2000)-optimized.mp4").write_bytes(b"biblioteca")
    origen = tmp_path / "origen.mkv"
    origen.write_bytes(b"v")
    job = OptimizationJob(input_path=str(origen), output_path="Peli (2000)")
    ejecutor = MagicMock()
    servicio = build_service(
        _Cola(job),
        library=FilesystemOptimizedLibrary(str(tmp_path)),
        runner=ejecutor,
    )

    servicio.start_optimization("job")

    assert job.status == "failed"
    assert "ya existe" in job.error_message
    ejecutor.run.assert_not_called()
