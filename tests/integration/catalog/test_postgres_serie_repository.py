"""Tests de integración - PostgresSerieRepository"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.serie_repository import PostgresSerieRepository
from infrastructure.database.models.base import Base
from src.catalog.domain.models import Serie, Episode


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


class TestPostgresSerieRepository:
    def test_save_and_get_by_id(self, session):
        repo = PostgresSerieRepository(session)
        serie = Serie(name="Breaking Bad", year_start=2008, path="/media/bb")
        saved = repo.save(serie)

        assert saved.id is not None
        found = repo.get_by_id(str(saved.id))
        assert found is not None
        assert found.name == "Breaking Bad"

    def test_get_with_episodes(self, session):
        repo = PostgresSerieRepository(session)
        ep1 = Episode(season=1, episode_number=1, title="Pilot")
        ep2 = Episode(season=1, episode_number=2, title="Second")
        serie = Serie(name="X", episodes=[ep1, ep2])
        saved = repo.save(serie)

        found = repo.get_with_episodes(str(saved.id))
        assert found is not None
        assert len(found.episodes) == 2

    def test_list_paginated(self, session):
        repo = PostgresSerieRepository(session)
        for i in range(5):
            repo.save(Serie(name=f"Serie {i}", year_start=2000 + i))

        items, total = repo.list_paginated(limit=2, offset=2)
        assert total == 5
        assert len(items) == 2
        assert items[0].name == "Serie 2"

    def test_delete(self, session):
        repo = PostgresSerieRepository(session)
        serie = repo.save(Serie(name="ToDelete"))
        assert repo.delete(str(serie.id)) is True
        assert repo.get_by_id(str(serie.id)) is None
