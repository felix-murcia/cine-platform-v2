"""Puertos de salida - Repositorio de optimización"""

from src.optimizer.domain.models import OptimizationJob


class IOptimizationJobRepository:
    """Puerto para persistencia de trabajos de optimización"""

    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    def update(self, job: OptimizationJob) -> OptimizationJob: ...

    def get_by_id(self, job_id: str) -> OptimizationJob | None: ...

    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]: ...

    def delete(self, job_id: str) -> bool: ...


class IOptimizationJobWriter:
    """Puerto para escritura de trabajos de optimización"""

    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    def update(self, job: OptimizationJob) -> OptimizationJob: ...
