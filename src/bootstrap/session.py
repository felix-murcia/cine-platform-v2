"""Factory de sesiones SQLAlchemy."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from src.shared.config import DATABASE_URL, DB_MAX_OVERFLOW, DB_POOL_SIZE
from src.shared.persistence.db_guard import install_ddl_guard

_engine = None
_Session = None


def _init_engine() -> None:
    global _engine, _Session
    if _engine is None:
        # SQLite (tests) no admite estos parámetros. El tiempo de conexión evita
        # que /health quede colgado si la base no responde.
        options = (
            {}
            if DATABASE_URL.startswith("sqlite")
            else {
                "pool_size": DB_POOL_SIZE,
                "max_overflow": DB_MAX_OVERFLOW,
                "connect_args": {"connect_timeout": 5},
            }
        )
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True, **options)
        # Guarda DDL: bloquea CREATE/DROP/ALTER/TRUNCATE en BD real (cine_platform)
        install_ddl_guard(_engine, DATABASE_URL)
        _Session = sessionmaker(bind=_engine, expire_on_commit=False)


def new_session() -> Session:
    _init_engine()
    assert _Session is not None
    return _Session()


@contextmanager
def discarded_session() -> Iterator[Session]:
    """Sesión cuyo trabajo se revierte siempre, aunque se confirme dentro.

    Cada commit o rollback interno opera sobre un savepoint de la transacción
    externa, que nunca se confirma. Sus bloqueos duran hasta el final, y la
    espera por bloqueos ajenos se limita para que no quede colgada.
    """
    _init_engine()
    assert _engine is not None
    with _engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(text("SET LOCAL lock_timeout = '5s'"))
        try:
            with Session(
                bind=connection,
                join_transaction_mode="create_savepoint",
                expire_on_commit=False,
            ) as session:
                yield session
        finally:
            transaction.rollback()
