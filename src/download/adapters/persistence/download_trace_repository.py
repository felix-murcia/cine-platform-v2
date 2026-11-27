"""Adaptador PostgreSQL de rastros de una descarga.

Los rastros son las filas de ``optimization_jobs`` que apuntan al torrent.
Un job antiguo puede no tener ``torrent_id``; en ese caso se identifica por
el nombre del torrent.
"""

from collections.abc import Sequence

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from src.download.domain.models import OptimizationTrace
from src.download.domain.ports.out import IDownloadTraceRepository
from src.optimizer.adapters.persistence.optimization_job_model import (
    OptimizationJobModel,
)
from src.optimizer.domain.ports.out import IOptimizationCanceller
from src.shared.persistence.repository_base import PostgresRepository


class PostgresDownloadTraceRepository(PostgresRepository, IDownloadTraceRepository):
    """Localiza, cancela y borra los jobs de optimización de una descarga."""

    def __init__(
        self,
        session: Session,
        optimizer: IOptimizationCanceller | None = None,
        auto_commit: bool = False,
    ):
        super().__init__(session, auto_commit=auto_commit)
        self._optimizer = optimizer

    def list_by_torrent(
        self, torrent_id: str, filename: str | None = None
    ) -> list[OptimizationTrace]:
        condition = OptimizationJobModel.torrent_id == torrent_id
        if filename:
            legacy = and_(
                OptimizationJobModel.torrent_id.is_(None),
                OptimizationJobModel.filename == filename,
            )
            condition = or_(condition, legacy)

        models = (
            self._session.query(OptimizationJobModel)
            .filter(condition)
            .order_by(OptimizationJobModel.created_at)
            .all()
        )
        return [
            OptimizationTrace(
                id=str(model.id),
                status=model.status,
                torrent_id=model.torrent_id,
                filename=model.filename,
            )
            for model in models
        ]

    def cancel(self, job_id: str) -> bool:
        if self._optimizer is None:
            return False
        return self._optimizer.cancel_optimization(job_id)

    def delete_many(self, job_ids: Sequence[str]) -> int:
        if not job_ids:
            return 0
        deleted = (
            self._session.query(OptimizationJobModel)
            .filter(OptimizationJobModel.id.in_(list(job_ids)))
            .delete(synchronize_session=False)
        )
        self._persist()
        return int(deleted)
