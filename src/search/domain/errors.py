"""Errores del dominio de búsqueda."""
from typing import Optional

from src.shared.exceptions import DomainException


class IndexerUnavailableError(DomainException):
    """Un indexador de torrents no pudo atender la búsqueda.

    Se lanza cuando el indexador no responde o responde con error. Nunca se
    traduce a una lista vacía: un fallo de infraestructura no es lo mismo que
    "sin resultados" para quien consume la búsqueda.
    """

    def __init__(self, message: str, indexer: Optional[str] = None):
        self.indexer = indexer
        super().__init__(message)
