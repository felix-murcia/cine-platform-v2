"""Rutas de API v1 - Búsqueda unificada (catálogo local + indexadores de torrents)"""

import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from src.bootstrap.container import auth_service
from src.bootstrap.deps import get_uow, jackett_indexer, prowlarr_indexer
from src.catalog.application.use_cases.search import (
    SearchUseCase as CatalogSearchUseCase,
)
from src.catalog.domain.models import Movie, Serie
from src.search.application.use_cases.parallel_search import ParallelSearchUseCase
from src.search.application.use_cases.search_content import SearchContentUseCase
from src.search.domain.errors import IndexerUnavailableError
from src.search.domain.models import SearchResult as TorrentSearchResult
from src.shared.config import JACKETT_ENABLED, PROWLARR_ENABLED
from src.shared.kernel.unit_of_work import UnitOfWork
from src.user.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)
from src.user.domain.ports.out.services import IAuthService


class SearchTorrentsRequest(BaseModel):
    """Cuerpo de la petición para POST /api/v1/search/torrents."""

    query: str = Field(..., min_length=1, description="Término de búsqueda")
    limit: int = Field(20, ge=1, le=100, description="Máximo de resultados")


router = APIRouter(prefix="/search", tags=["search"])
logger = logging.getLogger(__name__)


def _movie_to_result(m: Movie) -> dict:
    return {
        "type": "movie",
        "id": str(m.id),
        "title": m.title,
        "year": m.year,
        "thumbnail": m.thumbnail,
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
        "thumbnail": s.thumbnail,
        "total_seasons": s.total_seasons,
        "genre": s.genre,
        "imdb_rating": s.imdb_rating,
        "source": "catalog",
    }


def _torrent_to_result(r: TorrentSearchResult) -> dict:
    d = r.to_dict()
    d["type"] = "torrent"
    return d


def require_admin_for_torrents(
    request: Request,
    include_torrents: bool = Query(False),
    authorization: str | None = Header(None),
    auth: IAuthService = Depends(auth_service),
    uow: UnitOfWork = Depends(get_uow),
) -> None:
    """La busqueda de catalogo es publica; la de torrents, solo admin."""
    if include_torrents:
        require_admin(get_current_user(request, authorization, auth, uow))


@router.get(
    "",
    response_model=list[dict],
    dependencies=[Depends(require_admin_for_torrents)],
)
def search_content(
    q: str = Query(..., min_length=1, description="Término de búsqueda"),
    limit: int = Query(20, ge=1, le=100, description="Máximo de resultados por tipo"),
    offset: int = Query(0, ge=0, description="Desplazamiento"),
    include_torrents: bool = Query(
        False, description="Incluir resultados de indexadores torrent"
    ),
    uow: UnitOfWork = Depends(get_uow),
):
    """Busca contenido en el catálogo local y opcionalmente en indexadores de torrents."""
    # 1. Buscar en catálogo local (siempre)
    catalog_results = CatalogSearchUseCase(uow.movies, uow.series).execute(
        query=q, limit=limit, offset=offset
    )

    results: list[dict] = []
    results.extend(_movie_to_result(m) for m in catalog_results.movies.items)
    results.extend(_serie_to_result(s) for s in catalog_results.series.items)

    # 2. Opcional: buscar en indexadores de torrents (Prowlarr/Jackett)
    if include_torrents:
        from src.bootstrap.deps import prowlarr_indexer

        try:
            torrent_results = SearchContentUseCase(prowlarr_indexer()).execute(
                query=q, limit=limit
            )
            results.extend(_torrent_to_result(r) for r in torrent_results)
        except Exception:
            logger.warning(
                "Indexador de torrents no disponible en búsqueda local para q=%r",
                q,
                exc_info=True,
            )

    return results


@router.post(
    "/torrents",
    response_model=list[dict],
    dependencies=[Depends(require_admin), Depends(require_csrf)],
)
def search_torrents(
    request: SearchTorrentsRequest,
):
    """Busca en Prowlarr y Jackett en paralelo, unifica y ordena por seeders."""
    try:
        use_case = ParallelSearchUseCase(
            prowlarr_indexer(),
            jackett_indexer(),
            prowlarr_enabled=PROWLARR_ENABLED,
            jackett_enabled=JACKETT_ENABLED,
        )
        results = use_case.execute(query=request.query, limit=request.limit)
        return [_torrent_to_result(r) for r in results]
    except IndexerUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.get("/health", response_model=dict, dependencies=[Depends(require_admin)])
def search_health():
    """Verifica la disponibilidad de los servicios de búsqueda."""
    from src.bootstrap.deps import jackett_indexer, prowlarr_indexer

    return {
        "catalog": True,
        "prowlarr": SearchContentUseCase(prowlarr_indexer()).health(),
        "jackett": SearchContentUseCase(jackett_indexer()).health(),
    }
