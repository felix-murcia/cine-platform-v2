"""Referencias a un contenido guardadas por otros contextos.

``media_id`` es polimórfico: la base de datos no puede borrar en cascada.
"""

from abc import ABC, abstractmethod

from src.shared.kernel.media_type import MediaType


class IMediaReferencePurger(ABC):
    @abstractmethod
    def purge(self, media_type: MediaType, media_id: str) -> None:
        """Borra, sin confirmar, lo que el contexto guarda sobre ese contenido."""
