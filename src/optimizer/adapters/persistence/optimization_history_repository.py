"""Repositorio PostgreSQL del historial de optimizaciones."""

from src.optimizer.adapters.persistence.optimization_history_model import (
    OptimizationHistoryModel,
)
from src.optimizer.domain.models import OptimizationHistoryEntry
from src.optimizer.domain.ports.out import IOptimizationHistoryRepository
from src.shared.persistence.repository_base import PostgresRepository


def _model_to_domain(model: OptimizationHistoryModel) -> OptimizationHistoryEntry:
    return OptimizationHistoryEntry(
        id=str(model.id),
        job_id=str(model.job_id),
        status=model.status,
        created_at=model.created_at,
        torrent_id=model.torrent_id,
        torrent_name=model.torrent_name,
        movie_name=model.movie_name,
        category=model.category,
        input_file=model.input_file,
        output_file=model.output_file,
        output_filename=model.output_filename,
        profile=model.profile,
        optimization_start=model.optimization_start,
        optimization_end=model.optimization_end,
        optimization_duration_seconds=model.optimization_duration_seconds,
        error_message=model.error_message,
        file_size_bytes=model.file_size_bytes,
        original_size_bytes=model.original_size_bytes,
        compression_ratio=float(model.compression_ratio)
        if model.compression_ratio is not None
        else None,
    )


class PostgresOptimizationHistoryRepository(
    PostgresRepository, IOptimizationHistoryRepository
):
    def add(self, entry: OptimizationHistoryEntry) -> OptimizationHistoryEntry:
        model = OptimizationHistoryModel(
            id=entry.id,
            job_id=entry.job_id,
            torrent_id=entry.torrent_id,
            torrent_name=entry.torrent_name,
            movie_name=entry.movie_name,
            category=entry.category,
            input_file=entry.input_file,
            output_file=entry.output_file,
            output_filename=entry.output_filename,
            profile=entry.profile,
            optimization_start=entry.optimization_start,
            optimization_end=entry.optimization_end,
            optimization_duration_seconds=entry.optimization_duration_seconds,
            status=entry.status,
            error_message=entry.error_message,
            file_size_bytes=entry.file_size_bytes,
            original_size_bytes=entry.original_size_bytes,
            compression_ratio=entry.compression_ratio,
            created_at=entry.created_at,
        )
        self._session.add(model)
        self._persist()
        return _model_to_domain(model)

    def get_by_id(self, entry_id: str) -> OptimizationHistoryEntry | None:
        model = self._session.get(OptimizationHistoryModel, entry_id)
        return _model_to_domain(model) if model else None

    def list_entries(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationHistoryEntry]:
        query = self._session.query(OptimizationHistoryModel).order_by(
            OptimizationHistoryModel.created_at.desc(), OptimizationHistoryModel.id
        )
        if offset is not None:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        return [_model_to_domain(m) for m in query.all()]

    def delete(self, entry_id: str) -> bool:
        model = self._session.get(OptimizationHistoryModel, entry_id)
        if model is None:
            return False
        self._session.delete(model)
        self._persist()
        return True
