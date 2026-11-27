"""Factory de sesiones SQLAlchemy."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.shared.config import DATABASE_URL, DB_MAX_OVERFLOW, DB_POOL_SIZE
from src.shared.persistence.db_guard import install_ddl_guard

_engine = None
_Session = None


def _init_engine() -> None:
    global _engine, _Session
    if _engine is None:
        # SQLite (tests) no admite parámetros de tamaño de pool.
        pool = (
            {}
            if DATABASE_URL.startswith("sqlite")
            else {"pool_size": DB_POOL_SIZE, "max_overflow": DB_MAX_OVERFLOW}
        )
        _engine = create_engine(DATABASE_URL, pool_pre_ping=True, **pool)
        # Guarda DDL: bloquea CREATE/DROP/ALTER/TRUNCATE en BD real (cine_platform)
        install_ddl_guard(_engine, DATABASE_URL)
        _Session = sessionmaker(bind=_engine, expire_on_commit=False)


def new_session() -> Session:
    _init_engine()
    return _Session()
