"""Adaptador de salida cola de optimización - estado en memoria + persistencia SQL"""

import threading
from collections.abc import Callable

from sqlalchemy.orm import Session

from src.bootstrap.session import new_session
from src.optimizer.adapters.persistence.optimizer_repository import (
    PostgresOptimizationJobRepository,
)
from src.optimizer.domain.models import OptimizationJob
from src.optimizer.domain.ports.out import (
    IOptimizationJobRepository,
    IOptimizationQueue,
)


class OptimizationQueue(IOptimizationQueue):
    """Cola de trabajos de optimización.

    Persiste creando una sesión fresca por operación (thread-safe).
    """

    def __init__(self, session_factory: Callable[[], Session] = new_session):
        self._session_factory = session_factory
        self._lock = threading.Lock()

    def _repo(self) -> IOptimizationJobRepository:
        """Crea un repositorio fresco con sesión nueva para cada operación."""
        return PostgresOptimizationJobRepository(self._session_factory())

    def _with_repo(self, func):
        """Ejecuta una operación en una sesión nueva, confirmando su transacción."""
        repo = self._repo()
        session = repo._session
        try:
            result = func(repo)
            session.commit()
            return result
        except Exception:
            session.rollback()
            raise
        finally:
            # Cerrar la sesión para liberar la conexión al pool
            session.close()

    def enqueue(self, job: OptimizationJob) -> OptimizationJob:
        with self._lock:
            return self._with_repo(lambda repo: repo.save(job))

    def get_status(self, job_id: str) -> OptimizationJob | None:
        with self._lock:
            return self._with_repo(lambda repo: repo.get_by_id(job_id))

    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]:
        with self._lock:
            return self._with_repo(
                lambda repo: repo.list_jobs(limit=limit, offset=offset)
            )

    def list_active(self) -> list[OptimizationJob]:
        with self._lock:
            return self._with_repo(lambda repo: repo.list_active(limit=None))

    def update_job(self, job: OptimizationJob) -> bool:
        """Persiste cambios de estado/progreso de un trabajo existente."""
        with self._lock:

            def _update(repo):
                existing = repo.get_by_id(str(job.id))
                if existing is None:
                    return False
                repo.update(job)
                return True

            return self._with_repo(_update)

    def delete(self, job_id: str) -> bool:
        """Elimina un trabajo del historial."""
        with self._lock:

            def _delete(repo):
                ok = repo.delete(job_id)
                return ok

            return self._with_repo(_delete)
