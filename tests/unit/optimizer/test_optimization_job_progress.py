"""Tests unitarios del dominio: progreso del trabajo de optimización (RED)."""
from src.optimizer.domain.models import OptimizationJob


class TestOptimizationJobProgreso:
    def test_progreso_por_defecto_cero(self):
        job = OptimizationJob()
        assert job.progress == 0.0

    def test_update_progress_actualiza_y_clampa_a_rango(self):
        job = OptimizationJob()
        job.update_progress(45.5)
        assert job.progress == 45.5

    def test_update_progress_no_excede_cien(self):
        job = OptimizationJob()
        job.update_progress(150.0)
        assert job.progress == 100.0

    def test_update_progress_no_va_por_debajo_de_cero(self):
        job = OptimizationJob()
        job.update_progress(-10.0)
        assert job.progress == 0.0
