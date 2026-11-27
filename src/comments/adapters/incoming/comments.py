"""Rutas de API v1 - Comentarios"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.bootstrap.deps import get_uow
from src.comments.adapters.incoming.schemas import (
    CommentCreate,
    CommentOut,
    CommentPage,
)
from src.comments.application.use_cases.create_comment import (
    CreateCommentPayload,
    CreateCommentUseCase,
)
from src.comments.application.use_cases.delete_comment import DeleteCommentUseCase
from src.comments.application.use_cases.get_comment import GetCommentUseCase
from src.comments.application.use_cases.list_movie_comments import (
    ListMovieCommentsUseCase,
)
from src.comments.application.use_cases.update_comment import (
    UpdateCommentPayload,
    UpdateCommentUseCase,
)
from src.comments.domain.models import Comment
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.exceptions import NotFoundException
from src.shared.kernel.authentication import Principal
from src.shared.kernel.unit_of_work import UnitOfWork

router = APIRouter(prefix="/comments", tags=["comments"])


def _comment_out(c: Comment) -> CommentOut:
    return CommentOut(
        id=c.id,
        user_id=str(c.user_id),
        username=c.username,
        avatar_url=c.avatar_url,
        movie_id=str(c.movie_id),
        movie_title=c.movie_title,
        tmdb_id=c.tmdb_id,
        comment_text=c.comment_text,
        parent_comment_id=str(c.parent_comment_id) if c.parent_comment_id else None,
        is_spoiler=c.is_spoiler,
        is_edited=c.is_edited,
        likes_count=c.likes_count,
        is_reported=c.is_reported,
        is_hidden=c.is_hidden,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _usuario_id_session(current_user: Principal):
    return UUID(str(current_user.id))


def _es_autor_o_admin(comment: Comment, current_user: Principal) -> bool:
    """True si el usuario de la sesión es el autor del comentario o es admin."""
    if current_user.is_admin() or "ROLE_ADMIN" in current_user.roles:
        return True
    # comment.user_id es string; current_user.id es UUID. Comparar ambos como string.
    return str(comment.user_id) == str(current_user.id)


# ---------- Lectura pública (sin auth) ----------


@router.get("/movie/{movie_id}", response_model=CommentPage)
def list_comments_by_movie(
    movie_id: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
):
    result = ListMovieCommentsUseCase(uow.comments).execute(
        movie_id, limit=limit, offset=offset
    )
    return CommentPage(
        items=[_comment_out(c) for c in result.items],
        total=result.total,
        limit=limit,
        offset=offset,
    )


@router.get("/{comment_id}", response_model=CommentOut)
def get_comment(comment_id: str, uow: UnitOfWork = Depends(get_uow, use_cache=True)):
    try:
        comment = GetCommentUseCase(uow.comments).execute(comment_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        ) from None
    return _comment_out(comment)


# ---------- Escritura (usuario autenticado) ----------


@router.post("", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def create_comment(
    payload: CommentCreate,
    current_user: Principal = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Crea comentario. Autor y username se toman de la sesión.

    Rechaza 400 si el cliente envía user_id o username en el body.
    """
    if payload.user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id no permitido; se toma de la sesión",
        )
    if payload.username is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="username no permitido; se toma de la sesión",
        )
    user_id = _usuario_id_session(current_user)
    comment = CreateCommentUseCase(uow.comments).execute(
        CreateCommentPayload(
            user_id=user_id,
            username=current_user.username,
            avatar_url=current_user.avatar_url,
            movie_id=payload.movie_id or None,
            movie_title=payload.movie_title,
            tmdb_id=payload.tmdb_id,
            comment_text=payload.comment_text,
            parent_comment_id=payload.parent_comment_id or None,
            is_spoiler=payload.is_spoiler,
        )
    )
    return _comment_out(comment)


@router.put("/{comment_id}", response_model=CommentOut)
def update_comment(
    comment_id: str,
    payload: CommentCreate,
    current_user: Principal = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Actualiza comentario. Solo el autor o un admin."""
    try:
        existing = GetCommentUseCase(uow.comments).execute(comment_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        ) from None
    if not _es_autor_o_admin(existing, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No eres el autor de este comentario",
        )
    comment = UpdateCommentUseCase(uow.comments).execute(
        comment_id,
        UpdateCommentPayload(
            comment_text=payload.comment_text,
            is_spoiler=payload.is_spoiler,
        ),
    )
    return _comment_out(comment)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Elimina comentario. Solo el autor o un admin."""
    try:
        existing = GetCommentUseCase(uow.comments).execute(comment_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        ) from None
    if not _es_autor_o_admin(existing, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No eres el autor de este comentario",
        )
    try:
        DeleteCommentUseCase(uow.comments).execute(comment_id)
    except NotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
        ) from None
