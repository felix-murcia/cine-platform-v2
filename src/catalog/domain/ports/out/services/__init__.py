"""Puerto para servicio de metadatos externos"""


class IMetadataProvider:
    """Puerto para proveedor de metadatos (IMDB, TMDB)"""

    def fetch_metadata(
        self, title: str, imdb_id: str | None = None, media_type: str | None = None
    ) -> dict | None: ...


from src.catalog.domain.ports.out.services.iposter_service import IPosterService

__all__ = ["IMetadataProvider", "IPosterService"]
