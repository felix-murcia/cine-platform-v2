"""Puertos de salida - Repositorio y servicios de optimización"""

from abc import ABC, abstractmethod

from src.optimizer.domain.models import OptimizationHistoryEntry, OptimizationJob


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


class IEncoderService:
    """Puerto para servicio de codificación FFmpeg (optimización de video)."""

    def encode(self, input_path: str, output_path: str, profile: str) -> dict: ...

    def estimate_size(self, input_path: str, profile: str) -> int: ...

    def probe(self, file_path: str) -> dict:
        """Obtiene información técnica de un archivo de video vía API FFmpeg."""

    def get_video_info(self, file_path: str) -> dict:
        """Devuelve metadatos normalizados de un video (codec, resolución, duración)."""

    def check_health(self) -> bool:
        """Verifica que la API de FFmpeg está disponible."""

    def gpu_available(self) -> dict:
        """Devuelve {success, gpu_available, gpu_name} del servicio de FFmpeg."""


class IOptimizationQueue:
    """Puerto para cola de trabajos de optimización"""

    def enqueue(self, job: OptimizationJob) -> OptimizationJob: ...

    def get_status(self, job_id: str) -> OptimizationJob | None: ...

    def list_jobs(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationJob]: ...

    def cancel_job(self, job_id: str) -> bool: ...

    def update_job(self, job: OptimizationJob) -> bool: ...

    def delete(self, job_id: str) -> bool: ...


class IOptimizerAPI:
    """Puerto para comunicarse con la API de FFmpeg de forma asíncrona."""

    def start_optimization(
        self, input_path: str, output_path: str, params: list
    ) -> str:
        """Inicia una optimización en la API de FFmpeg. Devuelve el process_id."""

    def get_status(self, process_id: str) -> dict | None:
        """Obtiene el estado de una optimización en la API de FFmpeg."""

    def cancel_optimization(self, process_id: str) -> bool:
        """Cancela una optimización en la API de FFmpeg."""

    def check_gpu_available(self) -> dict:
        """Devuelve {success, gpu_available, gpu_name} del servicio de FFmpeg."""


class IOptimizationHistoryRepository:
    """Puerto para persistencia del historial de optimizaciones."""

    def add(self, entry: OptimizationHistoryEntry) -> OptimizationHistoryEntry: ...

    def get_by_id(self, entry_id: str) -> OptimizationHistoryEntry | None: ...

    def list_entries(
        self, limit: int | None = None, offset: int | None = None
    ) -> list[OptimizationHistoryEntry]: ...

    def delete(self, entry_id: str) -> bool: ...


class IOptimizationCanceller(ABC):
    """Cancela un trabajo deteniendo también la codificación en curso."""

    @abstractmethod
    def cancel_optimization(self, job_id: str) -> bool: ...
