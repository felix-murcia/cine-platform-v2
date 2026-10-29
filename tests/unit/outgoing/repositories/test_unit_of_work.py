"""Tests de aislamiento del Unit of Work (B5.1 - ADR-014).

Verifica:
- Una sesion SQLAlchemy compartida por todos los repositorios del UoW.
- commit() persiste cambios; rollback() los deshace.
- flush() envia cambios a la DB sin persistir.
"""
import os
import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from adapters.outgoing.repositories.postgresql.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from infrastructure.database.models import Base
from src.shared.kernel.unit_of_work import UnitOfWork


@pytest.fixture
def session() -> Session:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    sess = SessionLocal()
    try:
        yield sess
    finally:
        sess.close()
        os.unlink(path)


def test_uow_is_abstract():
    """UnitOfWork no se puede instanciar directamente."""
    with pytest.raises(TypeError):
        UnitOfWork()


def test_uow_shares_session_across_repositories(session: Session):
    """Todos los repositorios del UoW usan la misma sesion."""
    uow = SqlAlchemyUnitOfWork(session)
    assert uow.users._session is session
    assert uow.movies._session is session
    assert uow.progress._session is session
    assert uow.favorites._session is session
    assert uow.comments._session is session
    assert uow.watch_history._session is session
    assert uow.series._session is session
    assert uow.optimization_jobs._session is session
    assert uow.refresh_tokens._session is session


def test_uow_commit_persists(session: Session):
    """commit() persiste cambios hechos a traves de los repositorios."""
    uow = SqlAlchemyUnitOfWork(session)

    # Guardar un usuario a traves del repositorio del UoW
    from src.user.domain.models import User, UserRole
    from uuid import uuid4

    user = User(
        id=uuid4(),
        email="uow-test@example.com",
        username="uowtest",
        role=UserRole.USER,
    )
    uow.users.save(user)

    # Sin commit, los cambios estan en la sesion pero no persistidos
    # (flush ya se hizo dentro de save, pero no hay commit)
    uow.commit()

    # Después del commit, se puede leer desde una sesion nueva
    SessionLocal = sessionmaker(bind=session.get_bind())
    new_session = SessionLocal()
    try:
        from infrastructure.database.models.user import UserModel
        found = (
            new_session.query(UserModel)
            .filter(UserModel.email == "uow-test@example.com")
            .first()
        )
        assert found is not None
        assert found.email == "uow-test@example.com"
    finally:
        new_session.close()


def test_uow_rollback_discards(session: Session):
    """rollback() deshace cambios hechos directamente en la sesion del UoW."""
    uow = SqlAlchemyUnitOfWork(session)

    # Agregar un usuario directamente a la sesion (sin pasar por el repositorio
    # de PostgreSQL, que hace commit propio para backward compat).
    from infrastructure.database.models.user import UserModel
    from uuid import uuid4

    model = UserModel(
        id=str(uuid4()),
        email="rollback-test@example.com",
        username="rollbacktest",
    )
    session.add(model)
    uow.flush()

    # Dentro de la misma sesion, se puede leer
    found_before = session.query(UserModel).filter(
        UserModel.email == "rollback-test@example.com"
    ).first()
    assert found_before is not None

    # Rollback deshace el cambio
    uow.rollback()

    found_after = session.query(UserModel).filter(
        UserModel.email == "rollback-test@example.com"
    ).first()
    assert found_after is None


def test_uow_flush_without_commit(session: Session):
    """flush() envia cambios a la DB pero no persiste sin commit."""
    uow = SqlAlchemyUnitOfWork(session)

    from infrastructure.database.models.user import UserModel
    from uuid import uuid4

    model = UserModel(
        id=str(uuid4()),
        email="flush-test@example.com",
        username="flushtest",
    )
    session.add(model)
    uow.flush()  # flush sin commit

    # Dentro de la misma sesion, se puede leer (flush lo hizo visible)
    found_in_session = session.query(UserModel).filter(
        UserModel.email == "flush-test@example.com"
    ).first()
    assert found_in_session is not None

    # Pero sin commit, no persiste en la DB (sesion nueva no lo ve)
    SessionLocal = sessionmaker(bind=session.get_bind())
    new_session = SessionLocal()
    try:
        found = new_session.query(UserModel).filter(
            UserModel.email == "flush-test@example.com"
        ).first()
        assert found is None
    finally:
        new_session.close()


def test_uow_implements_unit_of_work_interface(session: Session):
    """SqlAlchemyUnitOfWork implementa la interfaz UnitOfWork."""
    uow = SqlAlchemyUnitOfWork(session)
    assert isinstance(uow, UnitOfWork)
    assert callable(uow.commit)
    assert callable(uow.rollback)
    assert callable(uow.flush)
