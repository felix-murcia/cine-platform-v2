"""Adaptador de salida PostgreSQL - Repositorio de trabajos de optimización"""

from src.optimizer.adapters.persistence.optimization_job_model import (
    OptimizationJobModel,
)
from src.optimizer.domain.models import ACTIVE_JOB_STATUSES, OptimizationJob
from src.optimizer.domain.ports.out import (
    IOptimizationJobRepository,
    IOptimizationJobWriter,
)
from src.shared.persistence.repository_base import PostgresRepository, id_value


def _job_model_to_domain(model: OptimizationJobModel) -> OptimizationJob:
    return OptimizationJob(
        id=str(model.id) if model.id else None,
        movie_id=str(model.movie_id),
        status=model.status,
        profile=model.profile,
        result_file_path=model.result_file_path,
        error_message=model.error_message,
        progress=getattr(model, "progress", 0.0) or 0.0,
        filename=getattr(model, "filename", None),
        input_path=getattr(model, "input_path", None),
        output_path=getattr(model, "output_path", None),
        torrent_id=getattr(model, "torrent_id", None),
        api_process_id=getattr(model, "api_process_id", None),
        eta=getattr(model, "eta", None),
        category=getattr(model, "category", None),
        created_at=getattr(model, "created_at", None),
        started_at=getattr(model, "started_at", None),
        completed_at=getattr(model, "completed_at", None),
    )


def _job_domain_to_model(job: OptimizationJob) -> OptimizationJobModel:
    model = OptimizationJobModel()
    job_id = id_value(job.id)
    if job_id:
        model.id = job_id
    model.movie_id = str(job.movie_id)
    model.status = job.status
    model.profile = job.profile
    model.result_file_path = job.result_file_path
    model.error_message = job.error_message
    model.progress = float(job.progress or 0.0)
    model.filename = job.filename
    model.input_path = job.input_path
    model.output_path = job.output_path
    model.torrent_id = job.torrent_id
    model.api_process_id = job.api_process_id
    model.eta = job.eta
    model.category = job.category
    model.created_at = job.created_at
    model.started_at = job.started_at
    model.completed_at = job.completed_at
    return model


class PostgresOptimizationJobRepository(
    PostgresRepository, IOptimizationJobRepository, IOptimizationJobWriter
):
    """Implementación PostgreSQL de IOptimizationJobRepository e IOptimizationJobWriter."""

    def save(self, job: OptimizationJob) -> OptimizationJob:
        model = _job_domain_to_model(job)
        self._session.add(model)
        self._persist()
        return _job_model_to_domain(model)

    def update(self, job: OptimizationJob) -> OptimizationJob:
        if not job.id:
            raise ValueError("job.id es requerido para actualizar")
        model = self._session.get(OptimizationJobModel, str(job.id))
        if model is None:
            raise ValueError(f"OptimizationJob {job.id} no existe")
        model.status = job.status
        model.profile = job.profile
        model.result_file_path = job.result_file_path
        model.error_message = job.error_message
        model.filename = job.filename
        model.input_path = job.input_path
        model.output_path = job.output_path
        model.torrent_id = job.torrent_id
        model.api_process_id = job.api_process_id
        model.eta = job.eta
        model.category = job.category
        model.started_at = job.started_at
        model.completed_at = job.completed_at
        # created_at es inmutable: no se sobrescribe en updates
        model.progress = float(job.progress or 0.0)
        self._persist()
        return _job_model_to_domain(model)

    def get_by_id(self, job_id: str) -> OptimizationJob | None:
        model = self._session.get(OptimizationJobModel, job_id)
        return _job_model_to_domain(model) if model else None

    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]:
        query = self._session.query(OptimizationJobModel).order_by(
            OptimizationJobModel.created_at.desc(), OptimizationJobModel.id
        )
        if offset is not None:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        models = query.all()
        return [_job_model_to_domain(m) for m in models]

    def list_active(self, limit: int | None) -> list[OptimizationJob]:
        models = (
            self._session.query(OptimizationJobModel)
            .filter(OptimizationJobModel.status.in_(ACTIVE_JOB_STATUSES))
            .order_by(OptimizationJobModel.created_at.desc())
            .limit(limit)
            .all()
        )
        return [_job_model_to_domain(m) for m in models]

    def delete(self, job_id: str) -> bool:
        model = self._session.get(OptimizationJobModel, job_id)
        if model is None:
            return False
        self._session.delete(model)
        self._persist()
        return True
