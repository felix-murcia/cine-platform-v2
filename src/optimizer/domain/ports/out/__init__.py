"""Puertos de salida - Repositorio y servicios de optimización"""

from abc import ABC, abstractmethod

from src.optimizer.domain.models import OptimizationHistoryEntry, OptimizationJob


class IOptimizationJobRepository(ABC):
    """Puerto para persistencia de trabajos de optimización"""

    @abstractmethod
    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    @abstractmethod
    def update(self, job: OptimizationJob) -> OptimizationJob: ...

    @abstractmethod
    def get_by_id(self, job_id: str) -> OptimizationJob | None: ...

    @abstractmethod
    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]: ...

    @abstractmethod
    def delete(self, job_id: str) -> bool: ...

    @abstractmethod
    def list_active(self, limit: int | None) -> list[OptimizationJob]:
        """Trabajos pendientes o en curso, del más reciente al más antiguo."""


class IOptimizationJobWriter(ABC):
    """Puerto para escritura de trabajos de optimización"""

    @abstractmethod
    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    @abstractmethod
    def update(self, job: OptimizationJob) -> OptimizationJob: ...


class IOptimizationJobStore(IOptimizationJobRepository, IOptimizationJobWriter):
    """Lectura y escritura de trabajos de optimización."""


class IEncoderService(ABC):
    """Puerto para servicio de codificación FFmpeg (optimización de video)."""

    @abstractmethod
    def estimate_size(self, input_path: str, profile: str) -> int: ...

    @abstractmethod
    def probe(self, file_path: str) -> dict:
        """Obtiene información técnica de un archivo de video vía API FFmpeg."""

    @abstractmethod
    def get_video_info(self, file_path: str) -> dict:
        """Devuelve metadatos normalizados de un video (codec, resolución, duración)."""

    @abstractmethod
    def check_health(self) -> bool:
        """Verifica que la API de FFmpeg está disponible."""

    @abstractmethod
    def gpu_available(self) -> dict:
        """Devuelve {success, gpu_available, gpu_name} del servicio de FFmpeg."""


class IOptimizationQueue(ABC):
    """Puerto para cola de trabajos de optimización"""

    @abstractmethod
    def enqueue(self, job: OptimizationJob) -> OptimizationJob: ...

    @abstractmethod
    def get_status(self, job_id: str) -> OptimizationJob | None: ...

    @abstractmethod
    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]: ...

    @abstractmethod
    def list_active(self) -> list[OptimizationJob]:
        """Todos los trabajos pendientes o en curso."""

    @abstractmethod
    def update_job(self, job: OptimizationJob) -> bool: ...

    @abstractmethod
    def delete(self, job_id: str) -> bool: ...


class IOptimizerAPI(ABC):
    """Puerto para comunicarse con la API de FFmpeg de forma asíncrona."""

    @abstractmethod
    def start_optimization(
        self, input_path: str, output_path: str, params: list
    ) -> str:
        """Inicia una optimización en la API de FFmpeg. Devuelve el process_id."""

    @abstractmethod
    def get_status(self, process_id: str) -> dict | None:
        """Obtiene el estado de una optimización en la API de FFmpeg."""

    @abstractmethod
    def cancel_optimization(self, process_id: str) -> bool:
        """Cancela una optimización en la API de FFmpeg."""

    @abstractmethod
    def check_gpu_available(self) -> dict:
        """Devuelve {success, gpu_available, gpu_name} del servicio de FFmpeg."""


class IOptimizationHistoryRepository(ABC):
    """Puerto para persistencia del historial de optimizaciones."""

    @abstractmethod
    def add(self, entry: OptimizationHistoryEntry) -> OptimizationHistoryEntry: ...

    @abstractmethod
    def get_by_id(self, entry_id: str) -> OptimizationHistoryEntry | None: ...

    @abstractmethod
    def list_entries(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationHistoryEntry]: ...

    @abstractmethod
    def delete(self, entry_id: str) -> bool: ...


class IOptimizationCanceller(ABC):
    """Cancela un trabajo deteniendo también la codificación en curso."""

    @abstractmethod
    def cancel_optimization(self, job_id: str) -> bool: ...


class IOptimizationStarter(ABC):
    @abstractmethod
    def start_optimization(self, job_id: str) -> str:
        """Lanza en segundo plano la optimización de un trabajo."""

    @abstractmethod
    def restart_optimization(self, job_id: str, allowed: frozenset[str]) -> bool:
        """Reinicia y lanza el trabajo si su estado está en `allowed`."""
