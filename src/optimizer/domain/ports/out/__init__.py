"""Puertos de salida - Repositorio y servicios de optimización"""
from typing import List, Optional
from src.optimizer.domain.models import OptimizationJob


class IOptimizationJobRepository:
    """Puerto para persistencia de trabajos de optimización"""

    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    def update(self, job: OptimizationJob) -> OptimizationJob: ...

    def get_by_id(self, job_id: str) -> Optional[OptimizationJob]: ...

    def list_jobs(self) -> List[OptimizationJob]: ...

    def delete(self, job_id: str) -> bool: ...


class IOptimizationJobWriter:
    """Puerto para escritura de trabajos de optimización"""

    def save(self, job: OptimizationJob) -> OptimizationJob: ...

    def update(self, job: OptimizationJob) -> OptimizationJob: ...


class IEncoderService:
    """Puerto para servicio de codificación FFmpeg"""

    def encode(self, input_path: str, output_path: str, profile: str) -> dict: ...

    def estimate_size(self, input_path: str, profile: str) -> int: ...


class IOptimizationQueue:
    """Puerto para cola de trabajos de optimización"""

    def enqueue(self, job: OptimizationJob) -> OptimizationJob: ...

    def get_status(self, job_id: str) -> Optional[OptimizationJob]: ...

    def list_jobs(self) -> List[OptimizationJob]: ...
