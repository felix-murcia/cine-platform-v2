"""Tests unitarios para ListActiveOptimizationJobsUseCase (RED)."""
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationQueue


class TestListActiveOptimizationJobsUseCase:
    def test_devuelve_solo_jobs_activos_queued_y_started(self):
        from src.optimizer.application.use_cases.list_active_optimization_jobs import (
            ListActiveOptimizationJobsUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        jq = MagicMock(); jq.id = "j1"; jq.status = "queued"; jq.progress = 0.0
        js = MagicMock(); js.id = "j2"; js.status = "started"; js.progress = 30.0
        jc = MagicMock(); jc.id = "j3"; jc.status = "completed"; jc.progress = 100.0
        mock_queue.list_jobs.return_value = [jq, js, jc]

        uc = ListActiveOptimizationJobsUseCase(mock_queue)
        result = uc.execute()

        assert len(result) == 2
        ids = {r["id"] for r in result}
        assert ids == {"j1", "j2"}
        for r in result:
            assert "progress" in r

    def test_devuelve_lista_vacia_si_no_hay_activos(self):
        from src.optimizer.application.use_cases.list_active_optimization_jobs import (
            ListActiveOptimizationJobsUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        jc = MagicMock(); jc.id = "j3"; jc.status = "completed"; jc.progress = 100.0
        mock_queue.list_jobs.return_value = [jc]
        uc = ListActiveOptimizationJobsUseCase(mock_queue)
        assert uc.execute() == []
