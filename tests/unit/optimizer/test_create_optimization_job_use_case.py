"""Tests TDD para CreateOptimizationJobUseCase"""
from uuid import UUID

from src.optimizer.application.use_cases.create_optimization_job import (
    CreateOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob


class FakeJobWriter:
    def __init__(self):
        self.saved = None

    def save(self, job: OptimizationJob) -> OptimizationJob:
        self.saved = job
        return job


class TestCreateOptimizationJobUseCase:
    def test_crea_trabajo_con_estado_por_defecto(self):
        writer = FakeJobWriter()
        use_case = CreateOptimizationJobUseCase(writer)

        job = use_case.execute("movie-1", None, "h264")

        assert job.movie_id == "movie-1"
        assert job.status == "queued"
        assert job.profile == "h264"
        assert writer.saved is job

    def test_crea_trabajo_con_estado_explicito(self):
        writer = FakeJobWriter()
        use_case = CreateOptimizationJobUseCase(writer)

        job = use_case.execute("movie-1", "started", "h265")

        assert job.status == "started"

    def test_rechaza_movie_id_vacio(self):
        writer = FakeJobWriter()
        use_case = CreateOptimizationJobUseCase(writer)

        try:
            use_case.execute("", "queued", "h264")
            assert False, "Debe rechazar movie_id vacío"
        except ValueError:
            pass

        assert writer.saved is None
