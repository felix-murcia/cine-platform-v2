"""Tests de integración - PostgresProgressRepository"""
import pytest
from uuid import UUID
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.progress_repository import PostgresProgressRepository
from infrastructure.database.models.base import Base
from src.player.domain.models import Progress, MediaType

UID1 = UUID("11111111-1111-1111-1111-111111111111")
UID2 = UUID("22222222-2222-2222-2222-222222222222")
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


class TestPostgresProgressRepository:
    def test_save_and_get_by_user_and_media(self, session):
        repo = PostgresProgressRepository(session)
        prog = Progress(
            user_id=str(UID1), media_type=MediaType.MOVIE,
            media_id=str(MID1), position=100, duration=1000,
        )
        saved = repo.save(prog)

        assert saved.id is not None
        found = repo.get_by_user_and_media(str(UID1), MediaType.MOVIE, str(MID1))
        assert found is not None
        assert found.position == 100

    def test_find_by_user(self, session):
        repo = PostgresProgressRepository(session)
        repo.save(Progress(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1)))
        repo.save(Progress(user_id=str(UID2), media_type=MediaType.MOVIE, media_id=str(MID1)))

        items = repo.find_by_user(str(UID1))
        assert len(items) == 1

    def test_mark_completed(self, session):
        repo = PostgresProgressRepository(session)
        prog = repo.save(
            Progress(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1), position=900, duration=1000)
        )
        repo.mark_completed(prog)

        found = repo.get_by_user_and_media(str(UID1), MediaType.MOVIE, str(MID1))
        assert found.is_completed is True
