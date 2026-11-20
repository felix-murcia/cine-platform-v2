"""Caso de uso: listar series agrupadas por género para carruseles por categoría."""

from src.catalog.domain.models import Serie
from src.catalog.domain.ports.out.repositories import ISerieReader


class ListSeriesByGenreUseCase:
    """Recupera todas las series y las agrupa por género.

    Cada género se renderiza como un carrusel independiente en el catálogo,
    igual que lo hace el legacy (una sección por carpeta/categoría).
    """

    def __init__(self, serie_reader: ISerieReader):
        self._serie_reader = serie_reader

    def execute(self) -> dict[str, list[Serie]]:
        """Devuelve {género: [series]} incluyendo series sin género."""
        items = self._serie_reader.list_all()
        grouped: dict[str, list[Serie]] = {}
        for serie in items:
            key = serie.genre or "Sin categoría"
            grouped.setdefault(key, []).append(serie)
        return grouped
