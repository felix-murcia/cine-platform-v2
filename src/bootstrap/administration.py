"""Composición de lo que administración pide a otros contextos."""

import asyncio

from fastapi import Depends
from sqlalchemy.orm import Session

from src.bootstrap.container import (
    media_storage,
    optimization_history_repository,
    optimization_job_repository,
    subtitle_service,
    subtitle_synchronizer,
    sync_clients,
)
from src.bootstrap.deps import get_session, get_uow
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.optimizer.application.use_cases.list_optimization_history import (
    ListOptimizationHistoryUseCase,
)
from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)
from src.player.application.use_cases.list_synced_subtitles import (
    ListSyncedSubtitlesUseCase,
)
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.config import SUBTITLE_CACHE_DIR


async def _ejecutar_y_cerrar(use_case, *clientes):
    """Los clientes HTTP asíncronos pertenecen al loop de esta ejecución."""
    try:
        return await use_case.execute()
    finally:
        for cliente in clientes:
            await cliente.close()


class _CatalogSync:
    def __init__(self, uow: SqlAlchemyUnitOfWork):
        self._uow = uow

    def execute(self) -> dict:
        from src.bootstrap.container import catalog_cache
        from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

        metadata, posters = sync_clients()
        use_case = SyncCatalogUseCase(
            movie_reader=self._uow.movies,
            movie_writer=self._uow.movies,
            serie_reader=self._uow.series,
            serie_writer=self._uow.series,
            metadata_provider=metadata,
            poster_service=posters,
            filename_parser=MediaFilenameParser(),
            movies_folder=MOVIES_FOLDER,
            series_folder=SERIES_FOLDER,
            catalog_cache=catalog_cache(),
            unit_of_work=self._uow,
            files=LocalFileSystem(),
        )
        return asyncio.run(_ejecutar_y_cerrar(use_case, metadata, posters)).dict()


class _OptimizationActivity:
    def __init__(self, session: Session):
        self._session = session

    def active_jobs(self, limit: int):
        return optimization_job_repository(self._session).list_active(limit)

    def history(self, limit: int):
        repo = optimization_history_repository(self._session)
        return ListOptimizationHistoryUseCase(repo).execute(limit=limit)


def catalog_sync(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> _CatalogSync:
    return _CatalogSync(uow)


def optimization_activity(
    session: Session = Depends(get_session),
) -> _OptimizationActivity:
    return _OptimizationActivity(session)


def subtitle_auto_sync(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    storage=Depends(media_storage),
) -> AutoSyncSubtitlesUseCase:
    return AutoSyncSubtitlesUseCase(
        uow=uow,
        storage=storage,
        subtitle_service=subtitle_service(),
        sync_service=subtitle_synchronizer(),
        cache_dir=SUBTITLE_CACHE_DIR,
        files=LocalFileSystem(),
    )


def synced_subtitles(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    storage=Depends(media_storage),
) -> ListSyncedSubtitlesUseCase:
    return ListSyncedSubtitlesUseCase(
        uow.movies, storage, SUBTITLE_CACHE_DIR, LocalFileSystem()
    )
