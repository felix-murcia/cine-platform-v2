"""Lo que el optimizador necesita de la unidad de trabajo."""

from typing import Protocol

from src.optimizer.domain.ports.out import (
    IOptimizationHistoryRepository,
    IOptimizationJobRepository,
    IOptimizationJobStore,
)
from src.optimizer.domain.ports.out.media import IMoviePaths


class OptimizationUnitOfWork(Protocol):
    @property
    def optimization_jobs(self) -> IOptimizationJobRepository: ...

    @property
    def optimization_history(self) -> IOptimizationHistoryRepository: ...

    def commit(self) -> None: ...


class OptimizerApiUnitOfWork(OptimizationUnitOfWork, Protocol):
    """La API además escribe trabajos y consulta la ruta de las películas."""

    @property
    def optimization_jobs(self) -> IOptimizationJobStore: ...

    @property
    def movies(self) -> IMoviePaths: ...
