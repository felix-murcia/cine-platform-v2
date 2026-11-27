"""Dependencias de la API v1 - resuelve repositorios del contenedor DI"""

from fastapi import Depends
from sqlalchemy.orm import Session

from src.bootstrap.container import (
    auth_service,
    download_trace_repository,
    downloaded_files_remover,
    encoder_service,
    ffmpeg_api_client,
    jackett_indexer,
    jwt_service,
    media_storage,
    metadata_provider,
    new_session,
    oauth2_client,
    optimization_queue,
    optimized_library,
    prowlarr_indexer,
    torrent_client,
    torrent_optimizer_service,
)
from src.bootstrap.unit_of_work import (
    SqlAlchemyUnitOfWork,
)
from src.shared.kernel.authentication import IAuthenticator
from src.shared.kernel.unit_of_work import UnitOfWork
from src.user.application.use_cases.authenticate import AuthenticateUseCase

__all__ = [
    "auth_service",
    "authenticator",
    "download_trace_repository",
    "downloaded_files_remover",
    "encoder_service",
    "ffmpeg_api_client",
    "get_session",
    "get_uow",
    "jackett_indexer",
    "jwt_service",
    "media_storage",
    "metadata_provider",
    "new_session",
    "oauth2_client",
    "optimization_queue",
    "optimized_library",
    "prowlarr_indexer",
    "torrent_client",
    "torrent_optimizer_service",
]


def get_uow():
    """Unit of Work por request: una sesion SQLAlchemy compartida por todos
    los repositorios. commit al final si no hay excepcion, rollback si la hay.

    Las dependencias de repositorio que reciban `uow` comparten la misma
    sesion, garantizando atomicidad entre operaciones de una misma request.
    """
    session = new_session()
    uow: UnitOfWork = SqlAlchemyUnitOfWork(session)
    try:
        yield uow
    except Exception:
        uow.rollback()
        raise
    else:
        uow.commit()
    finally:
        session.close()


def authenticator(
    tokens=Depends(auth_service),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
) -> IAuthenticator:
    """Autenticación de la petición, sobre la misma sesión que sus repositorios."""
    return AuthenticateUseCase(tokens, uow.users)


def get_session() -> Session:
    """Sesion SQLAlchemy por request (legacy/compatibilidad).

    NOTA: Con auto_commit=False por defecto en repositorios, el caller
    es responsable de commit/rollback. Preferir get_uow para atomicidad.
    """
    session = new_session()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    else:
        session.commit()
    finally:
        session.close()
