"""Tests de integración - PostgresUserRepository"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.outgoing.repositories.postgresql.user_repository import PostgresUserRepository
from infrastructure.database.models.base import Base
from src.user.domain.models import User, UserRole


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


class TestPostgresUserRepository:
    def test_save_and_find_by_id(self, session):
        repo = PostgresUserRepository(session)
        user = User(email="a@b.com", username="alice", role=UserRole.USER)
        saved = repo.save(user)

        assert saved.id is not None
        found = repo.find_by_id(str(saved.id))
        assert found is not None
        assert found.email == "a@b.com"

    def test_find_by_email(self, session):
        repo = PostgresUserRepository(session)
        repo.save(User(email="a@b.com", username="alice"))

        assert repo.find_by_email("a@b.com") is not None
        assert repo.find_by_email("nope@x.com") is None

    def test_find_by_oauth(self, session):
        repo = PostgresUserRepository(session)
        repo.save(User(email="a@b.com", username="alice", oauth_provider="google", oauth_id="123"))

        found = repo.find_by_oauth("google", "123")
        assert found is not None
        assert found.email == "a@b.com"

    def test_list_all(self, session):
        repo = PostgresUserRepository(session)
        repo.save(User(email="a@b.com", username="alice"))
        repo.save(User(email="c@d.com", username="carol"))

        users = repo.list_all()
        assert len(users) == 2

    def test_list_paginated(self, session):
        repo = PostgresUserRepository(session)
        for i in range(5):
            repo.save(User(email=f"u{i}@b.com", username=f"user{i}"))

        items, total = repo.list_paginated(limit=2, offset=0)
        assert len(items) == 2
        assert total == 5

        items, total = repo.list_paginated(limit=2, offset=2)
        assert len(items) == 2
        assert total == 5

        items, total = repo.list_paginated(limit=2, offset=4)
        assert len(items) == 1
        assert total == 5

        items, total = repo.list_paginated(limit=10, offset=0)
        assert len(items) == 5
        assert total == 5
