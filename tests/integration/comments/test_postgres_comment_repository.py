"""Tests de integración - PostgresCommentRepository"""
import pytest
from uuid import UUID
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.comment_repository import PostgresCommentRepository
from infrastructure.database.models.base import Base
from src.comments.domain.models import Comment

UID1 = UUID("11111111-1111-1111-1111-111111111111")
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


class TestPostgresCommentRepository:
    def test_save_and_find_by_id(self, session):
        repo = PostgresCommentRepository(session)
        c = Comment(
            user_id=str(UID1), username="alice",
            movie_id=str(MID1), movie_title="Dune",
            comment_text="Gran película",
        )
        saved = repo.save(c)

        assert saved.id is not None
        found = repo.find_by_id(str(saved.id))
        assert found is not None
        assert found.comment_text == "Gran película"

    def test_find_by_movie(self, session):
        repo = PostgresCommentRepository(session)
        repo.save(Comment(user_id=str(UID1), username="a", movie_id=str(MID1), movie_title="Dune", comment_text="c1"))
        repo.save(Comment(user_id=str(UID1), username="b", movie_id=str(MID1), movie_title="Dune", comment_text="c2"))
        MID2 = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        repo.save(Comment(user_id=str(UID1), username="c", movie_id=str(MID2), movie_title="X", comment_text="c3"))

        items = repo.find_by_movie(str(MID1), limit=10, offset=0)
        assert len(items) == 2

    def test_count_by_movie(self, session):
        repo = PostgresCommentRepository(session)
        repo.save(Comment(user_id=str(UID1), username="a", movie_id=str(MID1), movie_title="Dune", comment_text="c1"))
        repo.save(Comment(user_id=str(UID1), username="b", movie_id=str(MID1), movie_title="Dune", comment_text="c2"))
        MID2 = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        repo.save(Comment(user_id=str(UID1), username="c", movie_id=str(MID2), movie_title="X", comment_text="c3"))

        assert repo.count_by_movie(str(MID1)) == 2
        assert repo.count_by_movie(str(MID2)) == 1
        assert repo.count_by_movie("00000000-0000-0000-0000-000000000000") == 0

    def test_delete(self, session):
        repo = PostgresCommentRepository(session)
        c = repo.save(
            Comment(user_id=str(UID1), username="a", movie_id=str(MID1), movie_title="Dune", comment_text="c")
        )

        assert repo.delete(str(c.id)) is True
        assert repo.find_by_id(str(c.id)) is None
