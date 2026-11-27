"""Puerto para servicio de metadatos externos"""

from abc import ABC, abstractmethod


class IMetadataProvider(ABC):
    """Puerto para proveedor de metadatos (IMDB, TMDB)"""

    @abstractmethod
    async def fetch_metadata(
        self,
        title: str,
        imdb_id: str | None = None,
        media_type: str | None = None,
        year: int | None = None,
    ) -> dict | None: ...


from src.catalog.domain.ports.out.services.iposter_service import IPosterService

__all__ = ["IMetadataProvider", "IPosterService"]
