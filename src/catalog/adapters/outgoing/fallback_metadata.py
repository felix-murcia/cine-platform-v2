"""Proveedor de metadatos con reserva (ADR-033)."""

import logging

from src.catalog.domain.ports.out.services import IMetadataProvider

logger = logging.getLogger(__name__)


class FallbackMetadataAdapter(IMetadataProvider):
    def __init__(self, primary: IMetadataProvider, backup: IMetadataProvider):
        self._primary = primary
        self._backup = backup

    async def fetch_metadata(
        self,
        title: str,
        imdb_id: str | None = None,
        media_type: str | None = None,
        year: int | None = None,
    ) -> dict | None:
        query = (title, imdb_id, media_type, year)
        try:
            metadata = await self._primary.fetch_metadata(*query)
        except Exception:
            logger.warning(
                "Proveedor principal sin respuesta para '%s'", title, exc_info=True
            )
            metadata = None
        return metadata or await self._backup.fetch_metadata(*query)

    async def close(self):
        await self._primary.close()
        await self._backup.close()
