"""Tests TDD para UpdateOptimizationJobStatusUseCase"""
from src.optimizer.application.use_cases.update_optimization_job_status import (
    UpdateOptimizationJobStatusUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.shared.exceptions import NotFoundException


class FakeJobReader:
    def __init__(self, job=None):
        self._job = job

    def get_by_id(self, job_id: str):
        return self._job


class FakeJobWriter:
    def __init__(self):
        self.updated = None

    def update(self, job: OptimizationJob) -> OptimizationJob:
        self.updated = job
        return job


class TestUpdateOptimizationJobStatusUseCase:
    def test_actualiza_estado_de_trabajo_existente(self):
        job = OptimizationJob(movie_id="m1", status="queued", profile="h264")
        reader = FakeJobReader(job)
        writer = FakeJobWriter()
        use_case = UpdateOptimizationJobStatusUseCase(reader, writer)

        result = use_case.execute("job-1", "started")

        assert result is job
        assert writer.updated is job
        assert result.status == "started"

    def test_lanza_not_found_si_no_existe(self):
        reader = FakeJobReader(None)
        writer = FakeJobWriter()
        use_case = UpdateOptimizationJobStatusUseCase(reader, writer)

        try:
            use_case.execute("missing", "started")
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException as exc:
            assert exc.entity == "OptimizationJob"
            assert exc.entity_id == "missing"

    def test_rechaza_job_id_vacio(self):
        reader = FakeJobReader(OptimizationJob(movie_id="m1"))
        writer = FakeJobWriter()
        use_case = UpdateOptimizationJobStatusUseCase(reader, writer)

        try:
            use_case.execute("   ", "started")
            assert False, "Debe rechazar job_id vacío"
        except ValueError:
            pass

        assert writer.updated is None
