"""Colaborador de aplicación: invalidación de caché de catálogo.

Extraído de SyncCatalogUseCase para separar la responsabilidad de invalidar
la caché de forma segura con logging.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.catalog.domain.ports.out.cache.i_catalog_cache import ICatalogCache

logger = logging.getLogger(__name__)


class CacheInvalidator:
    """Invalida la caché de catálogo de forma segura."""

    def __init__(self, catalog_cache: ICatalogCache | None = None) -> None:
        self._catalog_cache = catalog_cache

    def invalidate_all(self) -> None:
        """Invalida toda la caché si está configurada."""
        if self._catalog_cache is None:
            return
        try:
            self._catalog_cache.invalidate_all()
        except Exception:
            logger.warning(
                "No se pudo invalidar la caché de catálogo",
                exc_info=True,
            )
