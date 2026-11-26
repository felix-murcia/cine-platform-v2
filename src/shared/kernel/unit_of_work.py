"""Unit of Work abstracto - patrón UoW para transacciones por request.

Política transaccional: los repositorios no confirman. El borde de entrada
confirma al terminar la operación y deshace si falla. Un caso de uso solo
llama a commit cuando lo que sigue exige que los datos ya estén persistidos
(efectos externos irreversibles o lotes confirmados elemento a elemento).

Cada contexto declara como Protocol los repositorios que necesita.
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
