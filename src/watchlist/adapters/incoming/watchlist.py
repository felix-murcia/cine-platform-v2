"""Rutas de API v1 - Watchlist (historial y favoritos)"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.bootstrap.deps import get_uow
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.adapters.pagination import OptionalLimit, OptionalOffset
from src.shared.kernel import MediaType
from src.shared.kernel.authentication import Principal
from src.watchlist.adapters.incoming.schemas import (
    FavoriteOut,
    FavoriteToggle,
    WatchHistoryOut,
)
from src.watchlist.application.use_cases.add_favorite import AddFavoriteUseCase
from src.watchlist.application.use_cases.add_to_watchlist import (
    AddToWatchlistUseCase,
)
from src.watchlist.application.use_cases.get_favorites import GetFavoritesUseCase
from src.watchlist.application.use_cases.get_watch_history import (
    GetWatchHistoryUseCase,
)
from src.watchlist.application.use_cases.record_watch_history import (
    RecordWatchHistoryUseCase,
)
from src.watchlist.application.use_cases.remove_favorite import (
    RemoveFavoriteUseCase,
)
from src.watchlist.application.use_cases.remove_from_watchlist import (
    RemoveFromWatchlistUseCase,
)
from src.watchlist.domain.models import Favorite, WatchlistItem
from src.watchlist.domain.ports.out.unit_of_work import WatchlistUnitOfWork

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


def _favorite_out(f: Favorite) -> FavoriteOut:
    return FavoriteOut(
        id=f.id,
        user_id=str(f.user_id),
        media_type=f.media_type.value,
        media_id=str(f.media_id),
        created_at=f.created_at,
    )


def _history_out(h) -> WatchHistoryOut:
    return WatchHistoryOut(
        id=h.id,
        user_id=str(h.user_id),
        media_type=h.media_type.value,
        media_id=str(h.media_id),
        duration_watched=h.duration_watched,
        watch_date=h.watch_date,
    )


def _usuario_id_session(current_user: Principal):
    """Devuelve el UUID de usuario de la sesion."""
    from uuid import UUID

    return UUID(str(current_user.id))


# ---------- Watch history ----------


@router.get("/history/me", response_model=list[WatchHistoryOut])
def list_watch_history_me(
    limit: OptionalLimit = None,
    offset: OptionalOffset = None,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Historial de reproduccion del usuario autenticado (/me).

    Comparte sesion con get_current_user a traves del mismo UoW:
    si la peticion toca watch_history y usuarios, usan la misma transaccion.
    """
    user_id = _usuario_id_session(current_user)
    items = GetWatchHistoryUseCase(uow.watch_history).execute(
        str(user_id), limit=limit, offset=offset
    )
    return [_history_out(h) for h in items]


@router.post(
    "/history", response_model=WatchHistoryOut, status_code=status.HTTP_201_CREATED
)
def record_watch_history(
    request: Request,
    media_type: str = Query("movie"),
    media_id: str = Query(...),
    duration_watched: int = Query(0, ge=0),
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Registra historial de reproduccion. user_id se toma de la sesion.

    Rechaza 400 si el cliente envia user_id en query.
    """
    user_id_query = request.query_params.get("user_id")
    if user_id_query is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesion",
        )
    user_id = _usuario_id_session(current_user)
    saved = RecordWatchHistoryUseCase(uow.watch_history).execute(
        str(user_id),
        MediaType(media_type),
        media_id,
        duration_watched,
    )
    return _history_out(saved)


# ---------- Favorites ----------


@router.get("/favorites/me", response_model=list[FavoriteOut])
def list_favorites_me(
    limit: OptionalLimit = None,
    offset: OptionalOffset = None,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Favoritos del usuario autenticado (/me)."""
    user_id = _usuario_id_session(current_user)
    items = GetFavoritesUseCase(uow.favorites).execute(
        str(user_id), limit=limit, offset=offset
    )
    return [_favorite_out(f) for f in items]


@router.get("/favorites/me/{media_type}/{media_id}")
def is_favorite_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Indica si el contenido es favorito del usuario autenticado (/me)."""
    user_id = _usuario_id_session(current_user)
    fav = uow.favorites.is_favorite(
        str(user_id),
        MediaType(media_type),
        media_id,
    )
    return {"favorite": fav}


@router.post(
    "/favorites", response_model=FavoriteOut, status_code=status.HTTP_201_CREATED
)
def add_favorite(
    request: Request,
    payload: FavoriteToggle,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Anade favorito. user_id se toma de la sesion.

    Rechaza 400 si el cliente envia user_id en query.
    """
    user_id_query = request.query_params.get("user_id")
    if user_id_query is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesion",
        )
    user_id = _usuario_id_session(current_user)
    result = AddFavoriteUseCase(uow.favorites).execute(
        str(user_id),
        MediaType(payload.media_type),
        payload.media_id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El contenido ya es favorito"
        )
    return _favorite_out(result)


@router.delete(
    "/favorites/me/{media_type}/{media_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_favorite_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Elimina favorito del usuario autenticado (/me)."""
    user_id = _usuario_id_session(current_user)
    ok = RemoveFavoriteUseCase(uow.favorites).execute(
        str(user_id),
        MediaType(media_type),
        media_id,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Favorite not found"
        )


# ---------- Watchlist (guardar para ver después) ----------


def _watchlist_item_out(item: WatchlistItem) -> dict:
    return {
        "id": str(item.id),
        "user_id": str(item.user_id),
        "media_type": item.media_type.value,
        "media_id": str(item.media_id),
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


@router.get("/me/{media_type}/{media_id}")
def is_in_watchlist_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Indica si el contenido está en el watchlist del usuario autenticado."""
    user_id = _usuario_id_session(current_user)
    in_list = uow.watchlist.is_in_watchlist(
        str(user_id),
        MediaType(media_type),
        media_id,
    )
    return {"in_watchlist": in_list}


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_to_watchlist(
    request: Request,
    payload: FavoriteToggle,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Añade contenido al watchlist. user_id se toma de la sesión."""
    user_id_query = request.query_params.get("user_id")
    if user_id_query is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesión",
        )
    user_id = _usuario_id_session(current_user)
    result = AddToWatchlistUseCase(uow.watchlist).execute(
        str(user_id),
        MediaType(payload.media_type),
        payload.media_id,
    )
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El contenido ya está en el watchlist",
        )
    return _watchlist_item_out(result)


@router.delete("/me/{media_type}/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: WatchlistUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Elimina contenido del watchlist del usuario autenticado."""
    user_id = _usuario_id_session(current_user)
    ok = RemoveFromWatchlistUseCase(uow.watchlist).execute(
        str(user_id),
        MediaType(media_type),
        media_id,
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Watchlist item not found"
        )
