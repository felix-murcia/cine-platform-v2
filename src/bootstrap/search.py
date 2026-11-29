"""Traducción del catálogo a resultados de búsqueda."""

from fastapi import Depends

from src.bootstrap.deps import get_uow
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.application.use_cases.search import SearchUseCase
from src.catalog.domain.models import Movie, Serie
from src.search.domain.ports.out import ICatalogSearch


def _poster_path(kind: str, media: Movie | Serie) -> str | None:
    """Solo pósters propios, nunca URL externas (hallazgo 98)."""
    return f"/api/v1/catalog/{kind}/{media.id}/poster" if media.has_poster else None


def _movie_to_result(m: Movie) -> dict:
    return {
        "type": "movie",
        "id": str(m.id),
        "title": m.title,
        "year": m.year,
        "thumbnail": _poster_path("movies", m),
        "duration": m.duration,
        "size": m.size,
        "genre": m.genre,
        "director": m.director,
        "imdb_rating": m.imdb_rating,
        "source": "catalog",
    }


def _serie_to_result(s: Serie) -> dict:
    return {
        "type": "serie",
        "id": str(s.id),
        "title": s.name,
        "year_start": s.year_start,
        "year_end": s.year_end,
        "thumbnail": _poster_path("series", s),
        "total_seasons": s.total_seasons,
        "genre": s.genre,
        "imdb_rating": s.imdb_rating,
        "source": "catalog",
    }


class _CatalogSearch(ICatalogSearch):
    def __init__(self, uow: SqlAlchemyUnitOfWork):
        self._uow = uow

    def search(self, query: str, limit: int, offset: int) -> list[dict]:
        found = SearchUseCase(self._uow.movies, self._uow.series).execute(
            query=query, limit=limit, offset=offset
        )
        return [
            *(_movie_to_result(m) for m in found.movies.items),
            *(_serie_to_result(s) for s in found.series.items),
        ]


def catalog_search(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> ICatalogSearch:
    return _CatalogSearch(uow)
