"""Tests del mapper de OptimizationJob <-> OptimizationJobModel."""
from datetime import datetime

from adapters.outgoing.repositories.postgresql.optimizer_repository import (
    _job_domain_to_model,
    _job_model_to_domain,
)
from src.optimizer.domain.models import OptimizationJob


def test_mapper_preserva_timestamps_y_eta():
    created = datetime(2026, 11, 17, 10, 0, 0)
    started = datetime(2026, 11, 17, 10, 1, 0)
    completed = datetime(2026, 11, 17, 10, 30, 0)
    job = OptimizationJob(
        id="4c4d3a53-2f41-4b4e-8f0c-9bb5d4a4c111",
        movie_id="4c4d3a53-2f41-4b4e-8f0c-9bb5d4a4c222",
        status="completed",
        profile="balanced",
        created_at=created,
        started_at=started,
        completed_at=completed,
        eta=0,
        category="sci_fi",
    )

    model = _job_domain_to_model(job)
    restored = _job_model_to_domain(model)

    assert restored.created_at == created
    assert restored.started_at == started
    assert restored.completed_at == completed
    assert restored.eta == 0
    assert restored.category == "sci_fi"


def test_mapper_sin_created_at_no_rompe_el_modelo():
    job = OptimizationJob(id="", movie_id="", created_at=None)

    model = _job_domain_to_model(job)

    assert model.created_at is None or isinstance(model.created_at, datetime)
