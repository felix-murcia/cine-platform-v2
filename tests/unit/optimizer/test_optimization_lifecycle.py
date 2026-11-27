"""H-03: arrancar y monitorizar son reglas de aplicación, sin hilos ni HTTP reales."""

from unittest.mock import MagicMock

from src.optimizer.adapters.outgoing.optimized_library import FilesystemOptimizedLibrary
from src.optimizer.domain.models import OptimizationJob
from tests.support.optimizer_service import build_service


class _Queue:
    def __init__(self, job):
        self.job = job

    def get_status(self, job_id):
        return self.job

    def update_job(self, job):
        return True

    def list_jobs(self, limit=None, offset=None):
        return [self.job]


class _Inline:
    """Ejecuta las tareas en orden inverso: primero la llamada al motor."""

    def __init__(self):
        self.tasks = []

    def run(self, task, *args):
        self.tasks.append((task, args))

    def drain(self):
        while self.tasks:
            task, args = self.tasks.pop()
            task(*args)


def test_un_trabajo_recorre_arranque_monitor_y_publicacion(tmp_path):
    source = tmp_path / "v.mkv"
    source.write_bytes(b"x")
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "Peli-(2000)-optimized.mp4").write_bytes(b"video")
    job = OptimizationJob(input_path=str(source), output_path="Peli (2000)")
    engine, client, runner = MagicMock(), MagicMock(), _Inline()
    engine.start_optimization.return_value = "p1"
    client.get_status.return_value = {"status": "completed"}
    library = FilesystemOptimizedLibrary(
        str(tmp_path / "lib"), shared_outputs=str(staging)
    )

    build_service(
        _Queue(job),
        engine,
        runner=runner,
        library=library,
        monitor_client=lambda: client,
    ).start_optimization(str(job.id))
    runner.drain()

    assert job.status == "completed"
    assert (tmp_path / "lib" / "Peli-(2000)-optimized.mp4").read_bytes() == b"video"
    client.close.assert_called_once_with()
