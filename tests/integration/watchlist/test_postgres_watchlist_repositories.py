"""Tests de integración - PostgresWatchHistoryRepository + PostgresFavoriteRepository"""
import pytest
from uuid import UUID
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.watchlist_repository import (
    PostgresWatchHistoryRepository,
    PostgresFavoriteRepository,
)
from infrastructure.database.models.base import Base
from src.watchlist.domain.models import WatchHistory, Favorite, MediaType

UID1 = UUID("11111111-1111-1111-1111-111111111111")
MID1 = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
MID2 = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")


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


class TestPostgresWatchHistoryRepository:
    def test_save_and_find_by_user(self, session):
        repo = PostgresWatchHistoryRepository(session)
        hist = WatchHistory(
            user_id=str(UID1), media_type=MediaType.MOVIE,
            media_id=str(MID1), duration_watched=500,
        )
        saved = repo.save(hist)

        assert saved.id is not None
        items = repo.find_by_user(str(UID1))
        assert len(items) == 1
        assert items[0].duration_watched == 500


class TestPostgresFavoriteRepository:
    def test_save_and_is_favorite(self, session):
        repo = PostgresFavoriteRepository(session)
        fav = Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1))
        saved = repo.save(fav)

        assert saved.id is not None
        assert repo.is_favorite(str(UID1), MediaType.MOVIE, str(MID1)) is True
        assert repo.is_favorite(str(UID1), MediaType.MOVIE, str(MID2)) is False

    def test_find_by_user(self, session):
        repo = PostgresFavoriteRepository(session)
        repo.save(Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1)))
        repo.save(Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID2)))
        repo.save(Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1)))

        items = repo.find_by_user(str(UID1))
        assert len(items) == 3

    def test_delete(self, session):
        repo = PostgresFavoriteRepository(session)
        repo.save(Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1)))

        assert repo.delete(str(UID1), MediaType.MOVIE, str(MID1)) is True
        assert repo.is_favorite(str(UID1), MediaType.MOVIE, str(MID1)) is False
        assert repo.delete(str(UID1), MediaType.MOVIE, str(MID1)) is False
