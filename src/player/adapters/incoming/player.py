"""Rutas de API v1 - Reproductor (progreso de reproduccion y emision de stream)"""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.bootstrap.container import stream_token_service
from src.bootstrap.deps import get_uow
from src.player.adapters.incoming.media_params import require_media
from src.player.adapters.incoming.schemas import (
    ProgressCreate,
    ProgressOut,
    StreamProgressOut,
    StreamSourceOut,
)
from src.player.application.use_cases.complete_progress import (
    CompleteProgressUseCase,
)
from src.player.application.use_cases.get_continue_watching import (
    GetContinueWatchingUseCase,
)
from src.player.application.use_cases.issue_stream_source import (
    IssueStreamSourceUseCase,
)
from src.player.application.use_cases.track_progress import TrackProgressUseCase
from src.player.application.use_cases.unwatch import UnwatchUseCase
from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.unit_of_work import CardUnitOfWork, ProgressUnitOfWork
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.kernel.authentication import Principal

router = APIRouter(prefix="/player", tags=["player"])

_token_service = stream_token_service()


def _resume_out(p: Progress | None) -> StreamProgressOut | None:
    if p is None:
        return None
    return StreamProgressOut(
        position=p.position,
        duration=p.duration,
        is_completed=p.is_completed,
        can_resume=True,
    )


def _progress_out(p: Progress) -> ProgressOut:
    return ProgressOut(
        id=p.id,
        user_id=str(p.user_id),
        media_type=p.media_type.value,
        media_id=str(p.media_id),
        position=p.position,
        duration=p.duration,
        is_completed=p.is_completed,
        watch_count=p.watch_count,
    )


@router.get("/progress/me", response_model=list[ProgressOut])
def list_progress_me(
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Progreso de reproduccion del usuario autenticado (/me)."""
    user_id = str(current_user.id)
    items = uow.progress.find_by_user(user_id)
    return [_progress_out(p) for p in items]


@router.get("/progress/me/{media_type}/{media_id}", response_model=ProgressOut)
def get_progress_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Progreso del usuario autenticado para un contenido (/me)."""
    user_id = str(current_user.id)
    p = uow.progress.get_by_user_and_media(
        user_id,
        MediaType(media_type),
        media_id,
    )
    if p is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Progress not found"
        )
    return _progress_out(p)


@router.delete(
    "/progress/me/{media_type}/{media_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def unwatch_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Deja el contenido como nunca visto para el usuario autenticado."""
    UnwatchUseCase(uow.progress).execute(
        str(current_user.id), MediaType(media_type), media_id
    )


@router.post(
    "/progress", response_model=ProgressOut, status_code=status.HTTP_201_CREATED
)
def upsert_progress(
    payload: ProgressCreate,
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Upsert de progreso. user_id se toma de la sesion.

    Rechaza 400 si el cliente envia user_id en el body.
    """
    if payload.user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesion",
        )
    saved = TrackProgressUseCase(uow.progress).execute(
        user_id=str(current_user.id),
        media_type=MediaType(payload.media_type),
        media_id=payload.media_id,
        position=payload.position,
        duration=payload.duration,
        is_completed=payload.is_completed,
        watch_count=payload.watch_count,
    )
    return _progress_out(saved)


@router.post(
    "/progress/me/{media_type}/{media_id}/complete", response_model=ProgressOut
)
def mark_completed_me(
    media_type: str,
    media_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Marca completado el progreso del usuario autenticado (/me)."""
    user_id = str(current_user.id)
    updated = CompleteProgressUseCase(uow.progress).execute(
        user_id, MediaType(media_type), media_id
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Progress not found"
        )
    return _progress_out(updated)


@router.get("/continue-watching/me", response_model=list[ProgressOut])
def continue_watching_me(
    current_user: Principal = Depends(get_current_user),
    uow: ProgressUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Contenido en reproduccion del usuario autenticado (/me)."""
    user_id = str(current_user.id)
    items = GetContinueWatchingUseCase(uow.progress).execute(user_id)
    return [_progress_out(p) for p in items]


@router.get(
    "/stream/{media_type}/{media_id}", response_model=StreamSourceOut, tags=["player"]
)
def stream_media(
    media_type: str,
    media_id: str,
    user_id: str = Query(default=None),
    current_user: Principal = Depends(get_current_user),
    uow: CardUnitOfWork = Depends(get_uow, use_cache=True),
):
    """Emite la URL firmada para reproducir un medio (ADR-018, hibrido).

    - Cookie httpOnly via get_current_user (sin cookie -> 401).
    - user_id en query -> 400 (se toma de la sesion, regla Fase 5b).
    - media_type valido (movie/episode) -> 400.
    - media_id UUID valido -> 400 (path traversal).
    - Medio existe en catalogo -> 404 (no firmamos para medios inexistentes).
    - Devuelve stream_url con token firmado (valido 6 h) + expires_at ISO UTC.
    """
    # user_id en query no permitido (regla Fase 5b)
    if user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesion",
        )

    require_media(media_type, media_id)

    source = IssueStreamSourceUseCase(uow, _token_service).execute(
        str(current_user.id), media_type, media_id
    )
    if source is None:
        kind = "Movie" if media_type == MediaType.MOVIE.value else "Episode"
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"{kind} not found"
        )

    return StreamSourceOut(
        stream_url=f"/api/v1/stream/{media_type}/{media_id}?token={source.token}",
        movie_id=media_id,
        title=source.title,
        poster=(
            f"/api/v1/catalog/{source.poster_owner}/poster"
            if source.poster_owner
            else None
        ),
        progress=_resume_out(source.resume),
        expires_at=source.expires_at.isoformat(),
    )
