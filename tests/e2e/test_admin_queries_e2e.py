"""Consultas del panel admin contra PostgreSQL (H-01)."""

from uuid import uuid4
from src.bootstrap.container import (
    new_session,
    optimization_job_repository,
    statistics_source,
)
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import IOptimizationJobRepository


def test_list_active_forma_parte_del_puerto():
    assert "list_active" in IOptimizationJobRepository.__abstractmethods__


def test_trabajos_activos_y_estadisticas(client):
    session = new_session()
    try:
        jobs = optimization_job_repository(session)
        before = {job.id for job in jobs.list_active(100)}
        for status in ("running", "completed"):
            jobs.save(OptimizationJob(movie_id=str(uuid4()), status=status))

        added = [j for j in jobs.list_active(100) if j.id not in before]
        source = statistics_source(session)

        assert [j.status for j in added] == ["running"]
        assert source.count_movies() >= 0
        assert source.count_series() >= 0
        assert source.count_users() >= 0
        assert source.count_completed_optimizations() >= 0
    finally:
        session.rollback()
        session.close()
