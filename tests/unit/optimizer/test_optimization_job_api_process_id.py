"""Tests unitarios del dominio: campo api_process_id en OptimizationJob (RED)."""
from src.optimizer.domain.models import OptimizationJob


class TestOptimizationJobApiProcessId:
    def test_api_process_id_por_defecto_none(self):
        job = OptimizationJob()
        assert job.api_process_id is None

    def test_api_process_id_se_puede_asignar(self):
        job = OptimizationJob()
        job.api_process_id = "proc-123"
        assert job.api_process_id == "proc-123"
