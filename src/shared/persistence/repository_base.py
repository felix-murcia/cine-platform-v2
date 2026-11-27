"""Clase base para repositorios PostgreSQL"""

from typing import TypeVar

from sqlalchemy.orm import Session

ZERO_UUID = "00000000-0000-0000-0000-000000000000"


def id_value(value) -> str | None:
    """Devuelve el id como string, o None si es el placeholder UUID(int=0)."""
    if value is None:
        return None
    s = str(value)
    if s == ZERO_UUID:
        return None
    return s


T = TypeVar("T")


class PostgresRepository[T]:
    """Clase base con sesión SQLAlchemy compartida.

    ``auto_commit=True`` mantiene compatibilidad con usos legacy/standalone donde
    cada operación persiste inmediatamente. Los repositorios usados dentro de un
    Unit of Work deben crearse con ``auto_commit=False`` para que el UoW sea el
    único propietario del commit/rollback de la transacción.
    """

    def __init__(self, session: Session, auto_commit: bool = False):
        self._session = session
        self._auto_commit = auto_commit

    def _persist(self) -> None:
        """Persiste cambios según el modo transaccional configurado."""
        if self._auto_commit:
            self._session.commit()
        else:
            self._session.flush()

    def rollback(self) -> None:
        """Hace rollback de la sesión para recuperar de un error de flush.

        Tras una excepción de SQLAlchemy (ej. NumericValueOutOfRange,
        IntegrityError no capturada), la sesión queda en estado de rollback
        pendiente y cualquier operación posterior falla con
        PendingRollbackError. Este método limpia el estado para poder
        continuar con la siguiente operación.
        """
        self._session.rollback()
