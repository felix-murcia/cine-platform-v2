"""Tests del panel admin: stats de optimizaciones y historial desde optimization_history."""

from unittest.mock import Mock, MagicMock, patch

import pytest

from adapters.incoming.api.v1.admin import admin_jobs, admin_stats


class _FakeSession:
    pass


@pytest.mark.asyncio
async def test_admin_stats_cuenta_optimizaciones_desde_optimization_history():
    """La columna Optimizaciones del stats debe contar optimization_history (status=completed)."""
    session = MagicMock()
    session.query.return_value.filter.return_value.scalar.return_value = 7

    with patch("adapters.incoming.api.v1.admin.OptimizationHistoryModel") as mock_history, patch(
        "adapters.incoming.api.v1.admin.OptimizationJobModel"
    ) as mock_jobs:
        result = await admin_stats(session=session, _admin=Mock())

    assert result["optimizations"] == 7


@pytest.mark.asyncio
async def test_admin_jobs_historial_usa_list_optimization_history():
    """El tab Historial del admin debe nutrirse de optimization_history via use case."""
    session = MagicMock()
    entry = Mock()
    entry.id = "entry-1"
    entry.movie_name = "The Matrix"
    entry.torrent_name = None
    entry.output_filename = "The Matrix (1999) optimized"
    entry.category = "sci_fi"
    entry.status = "completed"
    entry.created_at = None
    entry.original_size_bytes = 1800000000
    entry.file_size_bytes = 900000000
    entry.compression_ratio = 50.0
    entry.optimization_duration_seconds = 600

    with patch("adapters.incoming.api.v1.admin.ListOptimizationHistoryUseCase") as mock_uc:
        mock_uc.return_value.execute.return_value = [entry]
        res = await admin_jobs(
            active=False,
            history=True,
            limit=20,
            session=session,
            _admin=Mock(),
        )

    assert res["success"] is True
    assert len(res["jobs"]) == 1
    assert res["jobs"][0]["name"] == "The Matrix"
    assert res["jobs"][0]["status"] == "completed"
    assert res["jobs"][0]["original_size_bytes"] == 1800000000
    assert res["jobs"][0]["optimized_size_bytes"] == 900000000
    assert res["jobs"][0]["compression_ratio"] == 50.0
