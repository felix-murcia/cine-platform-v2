"""Tests de integración - PostgresOptimizationJobRepository"""
import pytest
from uuid import UUID
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.optimizer_repository import PostgresOptimizationJobRepository
from infrastructure.database.models.base import Base
from src.optimizer.domain.models import OptimizationJob

MID1 = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine)
    return Session()


class TestPostgresOptimizationJobRepository:
    def test_save_and_get_by_id(self, session):
        repo = PostgresOptimizationJobRepository(session)
        job = OptimizationJob(movie_id=str(MID1), status="queued", profile="1080p")
        saved = repo.save(job)

        assert saved.id is not None
        found = repo.get_by_id(str(saved.id))
        assert found is not None
        assert found.status == "queued"

    def test_update_status(self, session):
        repo = PostgresOptimizationJobRepository(session)
        job = repo.save(OptimizationJob(movie_id=str(MID1), status="queued"))
        job.status = "running"
        updated = repo.update(job)

        assert updated.status == "running"

    def test_list_jobs(self, session):
        repo = PostgresOptimizationJobRepository(session)
        MID2 = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        repo.save(OptimizationJob(movie_id=str(MID1), status="queued"))
        repo.save(OptimizationJob(movie_id=str(MID2), status="completed"))

        jobs = repo.list_jobs()
        assert len(jobs) == 2
