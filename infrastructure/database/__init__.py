"""Conexión a base de datos"""
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from src.shared.config import DATABASE_URL, DB_POOL_SIZE

# Async engine for SQLAlchemy
_engine: AsyncEngine = None


def get_engine() -> AsyncEngine:
    """Obtiene el motor de base de datos async"""
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
            pool_size=DB_POOL_SIZE,
            pool_pre_ping=True,
            echo=True,
        )
    return _engine


def get_session():
    """Obtiene sesión de base de datos"""
    engine = get_engine()
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    return async_session()


Base = declarative_base()