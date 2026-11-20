"""Caso de uso: listar películas agrupadas por género para carruseles por categoría."""

from src.catalog.domain.models import Movie
from src.catalog.domain.ports.out.repositories import IMovieReader


class ListMoviesByGenreUseCase:
    """Recupera todas las películas y las agrupa por género.

    Cada género se renderiza como un carrusel independiente en el catálogo,
    igual que lo hace el legacy (una sección por carpeta/categoría).
    """

    def __init__(self, movie_reader: IMovieReader):
        self._movie_reader = movie_reader

    def execute(self) -> dict[str, list[Movie]]:
        """Devuelve {género: [películas]} incluyendo películas sin género."""
        items, _ = self._movie_reader.list_paginated(limit=10000, offset=0)
        grouped: dict[str, list[Movie]] = {}
        for movie in items:
            key = movie.genre or "Sin categoría"
            grouped.setdefault(key, []).append(movie)
        return grouped
