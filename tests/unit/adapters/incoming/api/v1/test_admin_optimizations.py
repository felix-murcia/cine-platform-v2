"""Tests del panel admin: stats de optimizaciones y historial desde optimization_history."""

from unittest.mock import Mock, MagicMock, patch

import pytest

from src.administration.adapters.incoming.admin import admin_jobs, admin_stats
from src.bootstrap.administration import optimization_activity
from src.optimizer.domain.models import OptimizationHistoryEntry


class _FakeSession:
    pass


def test_admin_stats_cuenta_optimizaciones_desde_optimization_history():
    """La columna Optimizaciones del stats debe contar optimization_history (status=completed)."""
    session = MagicMock()
    session.query.return_value.filter.return_value.scalar.return_value = 7

    result = admin_stats(session=session, _admin=Mock())

    assert result["optimizations"] == 7


def test_admin_jobs_historial_usa_list_optimization_history():
    """El tab Historial del admin debe nutrirse de optimization_history via use case."""
    session = MagicMock()
    entry = OptimizationHistoryEntry(
        id="entry-1",
        job_id="job-1",
        status="completed",
        created_at=None,
        movie_name="The Matrix",
        output_filename="The Matrix (1999) optimized",
        category="sci_fi",
        original_size_bytes=1800000000,
        file_size_bytes=900000000,
        compression_ratio=50.0,
        optimization_duration_seconds=600,
    ).to_dict()

    with patch("src.bootstrap.administration.ListOptimizationHistoryUseCase") as mock_uc:
        mock_uc.return_value.execute.return_value = [entry]
        res = admin_jobs(
            active=False,
            history=True,
            limit=20,
            activity=optimization_activity(session),
            _admin=Mock(),
        )

    assert res["success"] is True
    assert len(res["jobs"]) == 1
    assert res["jobs"][0]["name"] == "The Matrix"
    assert res["jobs"][0]["status"] == "completed"
    assert res["jobs"][0]["original_size_bytes"] == 1800000000
    assert res["jobs"][0]["optimized_size_bytes"] == 900000000
    assert res["jobs"][0]["compression_ratio"] == 50.0
