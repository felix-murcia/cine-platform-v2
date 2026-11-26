"""Lo que el optimizador necesita de la unidad de trabajo."""

from typing import Protocol

from src.optimizer.domain.ports.out import (
    IOptimizationHistoryRepository,
    IOptimizationJobRepository,
)


class OptimizationUnitOfWork(Protocol):
    @property
    def optimization_jobs(self) -> IOptimizationJobRepository: ...

    @property
    def optimization_history(self) -> IOptimizationHistoryRepository: ...

    def commit(self) -> None: ...
