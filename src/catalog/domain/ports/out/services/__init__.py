"""Puerto para servicio de metadatos externos"""
from typing import Dict, Optional


class IMetadataProvider:
    """Puerto para proveedor de metadatos (OMDB, TMDB)"""
    def fetch_metadata(self, title: str, imdb_id: Optional[str] = None) -> Optional[Dict]: ...