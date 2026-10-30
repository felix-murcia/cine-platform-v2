"""Tests de integración - PostgresWatchHistoryRepository + PostgresFavoriteRepository

Usa el fixture Postgres compartido de tests/conftest.py (DATABASE_URL real).
"""
from datetime import datetime, timezone
from uuid import UUID

from adapters.outgoing.repositories.postgresql.watchlist_repository import (
    PostgresWatchHistoryRepository,
    PostgresFavoriteRepository,
)
from src.watchlist.domain.models import WatchHistory, Favorite, MediaType

UID1 = UUID("11111111-1111-1111-1111-111111111111")
MID1 = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
MID2 = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")


class TestPostgresWatchHistoryRepository:
    def test_save_and_find_by_user(self, session):
        repo = PostgresWatchHistoryRepository(session)
        watched_at = datetime(2026, 10, 30, 12, 0, 0, tzinfo=timezone.utc)
        hist = WatchHistory(
            user_id=str(UID1), media_type=MediaType.MOVIE,
            media_id=str(MID1), duration_watched=500,
            watch_date=watched_at,
        )
        saved = repo.save(hist)

        assert saved.id is not None
        assert saved.watch_date is not None
        assert saved.watch_date.tzinfo is not None  # zona horaria preservada
        items = repo.find_by_user(str(UID1))
        assert len(items) == 1
        assert items[0].duration_watched == 500
        assert items[0].watch_date == watched_at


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

        items = repo.find_by_user(str(UID1))
        assert len(items) == 2

    def test_delete(self, session):
        repo = PostgresFavoriteRepository(session)
        repo.save(Favorite(user_id=str(UID1), media_type=MediaType.MOVIE, media_id=str(MID1)))

        assert repo.delete(str(UID1), MediaType.MOVIE, str(MID1)) is True
        assert repo.is_favorite(str(UID1), MediaType.MOVIE, str(MID1)) is False
        assert repo.delete(str(UID1), MediaType.MOVIE, str(MID1)) is False
