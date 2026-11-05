"""Puerto para servicio de metadatos externos"""
from typing import Dict, Optional


class IMetadataProvider:
    """Puerto para proveedor de metadatos (IMDB, TMDB)"""
    def fetch_metadata(
        self, title: str, imdb_id: Optional[str] = None, media_type: Optional[str] = None
    ) -> Optional[Dict]: ...


from src.catalog.domain.ports.out.services.iposter_service import IPosterService

__all__ = ["IMetadataProvider", "IPosterService"]