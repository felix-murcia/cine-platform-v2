"""Unit of Work abstracto - patrón UoW para transacciones por request.

Una implementación concreta expone los repositorios y controla
commit/rollback de la transacción. Los casos de uso no llaman a
commit/rollback: solo invocan repositorios. El UoW es el único
responsable de persistir o deshacer.
"""

from abc import ABC, abstractmethod


class UnitOfWork(ABC):
    """Contrato de Unit of Work.

    Implementaciones concretas exponen repositorios (propiedades) y
    controlan commit/rollback de la transacción subyacente.
    """

    @abstractmethod
    def commit(self) -> None:
        """Persiste los cambios de la transacción actual."""

    @abstractmethod
    def rollback(self) -> None:
        """Deshace los cambios de la transacción actual."""

    @abstractmethod
    def flush(self) -> None:
        """Hace flush sin commit (obtener IDs generados)."""
