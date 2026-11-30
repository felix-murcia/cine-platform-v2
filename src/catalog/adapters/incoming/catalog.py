"""Rutas de API v1 - Catalogo (peliculas y series)"""

import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from fastapi.encoders import jsonable_encoder

from src.bootstrap.container import catalog_cache
from src.bootstrap.deps import get_uow
from src.catalog.adapters.incoming.catalog_response_cache import read_through
from src.catalog.adapters.incoming.schemas import (
    MovieCreate,
    MovieListItemOut,
    MovieListPage,
    MovieOut,
    MoviePage,
    MovieUpdate,
    SerieCreate,
    SerieOut,
    SeriePage,
    SerieUpdate,
)
from src.catalog.application.use_cases.create_movie import CreateMovieUseCase
from src.catalog.application.use_cases.create_serie import CreateSerieUseCase
from src.catalog.application.use_cases.delete_movie import DeleteMovieUseCase
from src.catalog.application.use_cases.delete_serie import DeleteSerieUseCase
from src.catalog.application.use_cases.filter_movies import FilterMoviesUseCase
from src.catalog.application.use_cases.get_movie_detail import GetMovieDetailUseCase
from src.catalog.application.use_cases.list_movies_by_genre import (
    ListMoviesByGenreUseCase,
)
from src.catalog.application.use_cases.list_recent_movies import ListRecentMoviesUseCase
from src.catalog.application.use_cases.list_series_by_genre import (
    ListSeriesByGenreUseCase,
)
from src.catalog.application.use_cases.search import SearchUseCase
from src.catalog.application.use_cases.update_movie import UpdateMovieUseCase
from src.catalog.application.use_cases.update_serie import UpdateSerieUseCase
from src.catalog.domain.filters import MovieFilter
from src.catalog.domain.models import Movie, Serie
from src.catalog.domain.ports.out.repositories import (
    IMoviePosterReader,
    ISeriePosterReader,
)
from src.catalog.domain.ports.out.unit_of_work import CatalogUnitOfWork
from src.shared.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)
from src.shared.exceptions import NotFoundException
from src.shared.kernel.authentication import Principal

router = APIRouter(prefix="/catalog", tags=["catalog"])
logger = logging.getLogger(__name__)

# Las carátulas quedan fuera: una <img> no puede renovar la sesión (hallazgo 124).
_SESION = [Depends(get_current_user)]


def _commit_and_invalidate(uow: CatalogUnitOfWork) -> None:
    """Invalida tras confirmar: antes, otra petición repoblaría datos antiguos."""
    uow.commit()
    try:
        catalog_cache().invalidate_all()
    except Exception:
        logger.warning("No se pudo invalidar la caché de catálogo", exc_info=True)


# ---------- Movies ----------


def _movie_out(movie: Movie) -> MovieOut:
    """Convierte un modelo de dominio Movie en el DTO MovieOut para la API."""
    out = MovieOut.model_validate(movie)
    # Solo la imagen guardada, nunca la URL externa (hallazgo 99).
    if not (out.poster or "").startswith("data:"):
        out.poster = None
    return out


def _serie_out(serie: Serie, watched_ids: set[str] | None = None) -> SerieOut:
    """Convierte un modelo de dominio Serie en el DTO SerieOut para la API."""
    watched_ids = watched_ids or set()
    out = SerieOut.model_validate(serie)
    out.is_watched = str(serie.id) in watched_ids
    # Solo la imagen guardada, nunca la URL externa (hallazgo 98).
    out.poster = (
        f"/api/v1/catalog/series/{serie.id}/poster" if serie.has_poster else None
    )
    out.thumbnail = None
    return out


# ---------- helpers ----------


def _movie_list_out(movie: Movie, watched_ids: set[str] | None = None) -> dict:
    watched_ids = watched_ids or set()
    return {
        "id": movie.id,
        "title": movie.title,
        "year": movie.year,
        "genre": movie.genre,
        "has_poster": movie.has_poster,
        "language": movie.language,
        "created_at": movie.created_at,
        "is_watched": str(movie.id) in watched_ids,
    }


# ---------- Movies ----------


def _get_watched_movie_ids(user: Principal | None, uow: CatalogUnitOfWork) -> set[str]:
    """Obtiene IDs de películas vistas (completadas) para un usuario."""
    if user is None:
        return set()
    return uow.progress.get_watched_movie_ids(str(user.id))


def _get_movie_progress(
    user: Principal | None, uow: CatalogUnitOfWork
) -> dict[str, int]:
    """Porcentaje de las películas que el usuario tiene a medias."""
    if user is None:
        return {}
    return uow.progress.get_movie_progress_percents(str(user.id))


def _get_watched_serie_ids(user: Principal | None, uow: CatalogUnitOfWork) -> set[str]:
    """Obtiene IDs de series vistas (completadas) para un usuario."""
    if user is None:
        return set()
    return uow.progress.get_watched_serie_ids(str(user.id))


@router.get("/movies", response_model=MovieListPage)
def list_movies(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sort: str = Query("created_at", pattern="^(title|year|created_at)$"),
    dir: str = Query("desc", pattern="^(asc|desc)$"),
    uow: CatalogUnitOfWork = Depends(get_uow),
    current_user: Principal | None = Depends(get_current_user),
):
    return _list_movies(limit, offset, sort, dir, uow=uow, current_user=current_user)


@router.get("/movies/recent", response_model=list[MovieListItemOut])
def list_recent_movies(
    limit: int = Query(24, ge=1, le=100),
    uow: CatalogUnitOfWork = Depends(get_uow),
    current_user: Principal | None = Depends(get_current_user),
):
    """Devuelve las películas más recientes (sección Novedades) sin poster Base64."""
    return _list_recent_movies(limit, uow, current_user)


# ---------- Internal handler functions (for unit testing) ----------


def _list_movies(
    limit: int,
    offset: int,
    sort: str = "created_at",
    dir: str = "desc",
    *,
    uow: CatalogUnitOfWork,
    current_user: Principal | None = None,
) -> MovieListPage:
    watched_ids = _get_watched_movie_ids(current_user, uow)
    percents = _get_movie_progress(current_user, uow)
    cache = catalog_cache()

    def build() -> MovieListPage:
        items, total = uow.movies.list_paginated(
            limit=limit, offset=offset, sort=sort, dir=dir
        )
        return MovieListPage(
            items=[MovieListItemOut(**_movie_list_out(m)) for m in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    result = read_through(
        _cached_page(cache.get_movies_list(limit, offset, sort, dir)),
        build,
        lambda page: cache.set_movies_list(
            limit, offset, sort, dir, page.model_dump(mode="json")
        ),
        f"el listado de películas (limit={limit}, offset={offset})",
    )
    # La caché se comparte entre usuarios: lo de cada uno se aplica al leerla.
    for item in result.items:
        item.is_watched = str(item.id) in watched_ids
        item.progress_percent = percents.get(str(item.id), 0)
    return result


def _cached_page(cached) -> MovieListPage | None:
    if cached is None:
        return None
    try:
        return MovieListPage.model_validate(cached)
    except Exception:
        logger.warning(
            "Cache de listado de películas inválida; se ignora y se recalcula",
            exc_info=True,
        )
        return None


def _list_recent_movies(
    limit: int,
    uow: CatalogUnitOfWork,
    current_user: Principal | None = None,
) -> list[dict]:
    """Devuelve las películas más recientes (sección Novedades) sin poster Base64."""
    watched_ids = _get_watched_movie_ids(current_user, uow)
    percents = _get_movie_progress(current_user, uow)
    cache = catalog_cache()

    def build() -> list[dict]:
        recent = ListRecentMoviesUseCase(uow.movies).execute(limit=limit)
        return jsonable_encoder([_movie_list_out(m) for m in recent])

    movies = read_through(
        cache.get_movies_recent(limit),
        build,
        lambda value: cache.set_movies_recent(limit, value),
        f"las películas recientes (limit={limit})",
    )
    return [
        {
            **m,
            "is_watched": str(m.get("id")) in watched_ids,
            "progress_percent": percents.get(str(m.get("id")), 0),
        }
        for m in movies
    ]


@router.get("/movies/{movie_id}/poster")
def get_movie_poster(
    movie_id: str,
    request: Request,
    uow: CatalogUnitOfWork = Depends(get_uow),
):
    """Sirve el póster de una película; el navegador lo revalida en cada uso.

    El ETag se deriva de la versión de la película, de modo que una petición
    condicional responde 304 sin leer la imagen. Solo se sirven pósters
    guardados en la BD (hallazgo 97).
    """
    return _stored_poster(uow.movies, movie_id, request, "Movie")


def _stored_poster(
    posters: IMoviePosterReader | ISeriePosterReader,
    media_id: str,
    request: Request,
    kind: str,
) -> Response:
    version = posters.get_poster_version(media_id)
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"{kind} not found"
        )
    headers = {
        "Cache-Control": "public, no-cache",
        "ETag": f'"{media_id}-{version}"',
    }
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    poster = posters.get_poster(media_id)
    if poster is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Poster not found"
        )
    return Response(content=poster.content, media_type=poster.mime, headers=headers)


@router.get(
    "/movies/by-genre",
    response_model=dict[str, list[MovieListItemOut]],
    dependencies=_SESION,
)
def list_movies_by_genre(uow: CatalogUnitOfWork = Depends(get_uow)):
    """Devuelve todas las películas agrupadas por género sin posters Base64 en listado."""
    cache = catalog_cache()

    def build() -> dict:
        grouped = ListMoviesByGenreUseCase(uow.movies).execute()
        return jsonable_encoder(
            {g: [_movie_list_out(m) for m in movies] for g, movies in grouped.items()}
        )

    return read_through(
        cache.get_movies_by_genre(),
        build,
        cache.set_movies_by_genre,
        "películas por género",
    )


@router.get(
    "/series/by-genre", response_model=dict[str, list[SerieOut]], dependencies=_SESION
)
def list_series_by_genre(uow: CatalogUnitOfWork = Depends(get_uow)):
    """Devuelve todas las series agrupadas por género.

    El frontend renderiza un carrusel independiente por categoría/género,
    igual que lo hace el catálogo de películas.
    """
    cache = catalog_cache()

    def build() -> dict:
        grouped = ListSeriesByGenreUseCase(uow.series).execute()
        return jsonable_encoder(
            {g: [_serie_out(s) for s in series] for g, series in grouped.items()}
        )

    return read_through(
        cache.get_series_by_genre(),
        build,
        cache.set_series_by_genre,
        "series por género",
    )


@router.get("/movies/search", response_model=MoviePage, dependencies=_SESION)
def search_movies(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: CatalogUnitOfWork = Depends(get_uow),
):
    result = SearchUseCase(
        uow.movies,
        uow.series,
    ).execute(query=q, limit=limit, offset=offset)
    return MoviePage(
        items=[_movie_out(m) for m in result.movies.items],
        total=result.movies.total,
        limit=result.movies.limit,
        offset=result.movies.offset,
    )


@router.get("/movies/filter", response_model=MoviePage, dependencies=_SESION)
def filter_movies(
    genre: str | None = None,
    year: int | None = None,
    optimized_only: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: CatalogUnitOfWork = Depends(get_uow),
):
    filters = MovieFilter(genre=genre, year=year, optimized_only=optimized_only)
    page = FilterMoviesUseCase(uow.movies).execute(
        filters=filters, limit=limit, offset=offset
    )
    return MoviePage(
        items=[_movie_out(m) for m in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/movies/{movie_id}", response_model=MovieOut, dependencies=_SESION)
def get_movie(movie_id: str, uow: CatalogUnitOfWork = Depends(get_uow)):
    try:
        movie = GetMovieDetailUseCase(uow.movies).execute(movie_id)
    except NotFoundException as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found"
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return _movie_out(movie)


@router.post(
    "/movies",
    response_model=MovieOut,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def create_movie(
    payload: MovieCreate,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    movie = CreateMovieUseCase(uow.movies).execute(payload)
    _commit_and_invalidate(uow)
    return _movie_out(movie)


@router.put(
    "/movies/{movie_id}",
    response_model=MovieOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def update_movie(
    movie_id: str,
    payload: MovieUpdate,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    movie = UpdateMovieUseCase(
        uow.movies,
        uow.movies,
    ).execute(movie_id, payload)
    _commit_and_invalidate(uow)
    return _movie_out(movie)


@router.delete(
    "/movies/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def delete_movie(
    movie_id: str,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    try:
        DeleteMovieUseCase(uow.movies).execute(movie_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Movie not found"
        ) from None
    _commit_and_invalidate(uow)


# ---------- Series ----------


@router.get("/series", response_model=SeriePage)
def list_series(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: CatalogUnitOfWork = Depends(get_uow),
    current_user: Principal | None = Depends(get_current_user),
):
    return _list_series(limit, offset, uow, current_user)


def _list_series(
    limit: int,
    offset: int,
    uow: CatalogUnitOfWork,
    current_user: Principal | None = None,
) -> SeriePage:
    watched_ids = _get_watched_serie_ids(current_user, uow)
    items, total = uow.series.list_paginated(limit=limit, offset=offset)
    return SeriePage(
        items=[_serie_out(s, watched_ids) for s in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/series/search", response_model=SeriePage, dependencies=_SESION)
def search_series(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: CatalogUnitOfWork = Depends(get_uow),
):
    items, total = uow.series.search_paginated(query=q, limit=limit, offset=offset)
    return SeriePage(
        items=[_serie_out(s) for s in items], total=total, limit=limit, offset=offset
    )


@router.get("/series/{serie_id}/poster")
def get_serie_poster(
    serie_id: str,
    request: Request,
    uow: CatalogUnitOfWork = Depends(get_uow),
):
    """Sirve el póster de una serie guardado en la BD."""
    return _stored_poster(uow.series, serie_id, request, "Serie")


@router.get("/series/{serie_id}", response_model=SerieOut, dependencies=_SESION)
def get_serie(serie_id: str, uow: CatalogUnitOfWork = Depends(get_uow)):
    serie = uow.series.get_with_episodes(serie_id)
    if serie is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Serie not found"
        )
    return _serie_out(serie)


@router.post(
    "/series",
    response_model=SerieOut,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def create_serie(
    payload: SerieCreate,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    serie = CreateSerieUseCase(uow.series).execute(payload)
    _commit_and_invalidate(uow)
    return _serie_out(serie)


@router.put(
    "/series/{serie_id}",
    response_model=SerieOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def update_serie(
    serie_id: str,
    payload: SerieUpdate,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    serie = UpdateSerieUseCase(
        uow.series,
        uow.series,
    ).execute(serie_id, payload)
    _commit_and_invalidate(uow)
    return _serie_out(serie)


@router.delete(
    "/series/{serie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def delete_serie(
    serie_id: str,
    uow: CatalogUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    try:
        DeleteSerieUseCase(uow.series).execute(serie_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Serie not found"
        ) from None
    _commit_and_invalidate(uow)
