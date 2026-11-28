"""Puerto hacia la biblioteca de películas optimizadas."""

from abc import ABC, abstractmethod

from src.optimizer.domain.models import OptimizationJob


class IOptimizedLibrary(ABC):
    @abstractmethod
    def destination(self, job: OptimizationJob) -> str:
        """Ruta final dentro de la biblioteca. ValueError si la categoría no vale."""

    @abstractmethod
    def exists(self, path: str) -> bool: ...

    @abstractmethod
    def engine_input(self, path: str) -> str:
        """La entrada, tal como la ve el motor de codificación."""

    @abstractmethod
    def engine_output(self, path: str) -> str:
        """Dónde debe escribir el motor el resultado."""

    @abstractmethod
    def publish(self, path: str) -> bool:
        """Lleva el resultado del motor a su destino. False si no llega."""
