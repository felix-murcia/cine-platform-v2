"""Rutas de API v1 - Comentarios"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.bootstrap.deps import get_uow
from src.comments.adapters.incoming.schemas import (
    CommentCreate,
    CommentOut,
    CommentPage,
    CommentUpdate,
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
from src.comments.domain.models import Comment, NotCommentAuthorError
from src.comments.domain.ports.out.unit_of_work import CommentsUnitOfWork
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.exceptions import NotFoundException
from src.shared.kernel.authentication import Principal
from src.shared.kernel.ids import parse_id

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


def _optional_id(value: str | None, field: str) -> UUID | None:
    return parse_id(value, field) if value else None


def _usuario_id_session(current_user: Principal):
    return UUID(str(current_user.id))


def _no_encontrado() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
    )


def _no_es_autor() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="No eres el autor de este comentario",
    )


# ---------- Lectura (requiere sesión) ----------


@router.get(
    "/movie/{movie_id}",
    response_model=CommentPage,
    dependencies=[Depends(get_current_user)],
)
def list_comments_by_movie(
    movie_id: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: CommentsUnitOfWork = Depends(get_uow, use_cache=True),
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


@router.get(
    "/{comment_id}", response_model=CommentOut, dependencies=[Depends(get_current_user)]
)
def get_comment(
    comment_id: str, uow: CommentsUnitOfWork = Depends(get_uow, use_cache=True)
):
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
    uow: CommentsUnitOfWork = Depends(get_uow, use_cache=True),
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
            movie_id=_optional_id(payload.movie_id, "movie_id"),
            movie_title=payload.movie_title,
            tmdb_id=payload.tmdb_id,
            comment_text=payload.comment_text,
            parent_comment_id=_optional_id(
                payload.parent_comment_id, "parent_comment_id"
            ),
            is_spoiler=payload.is_spoiler,
        )
    )
    return _comment_out(comment)


@router.put("/{comment_id}", response_model=CommentOut)
def update_comment(
    comment_id: str,
    payload: CommentUpdate,
    current_user: Principal = Depends(get_current_user),
    uow: CommentsUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Actualiza comentario. Solo el autor o un admin."""
    try:
        comment = UpdateCommentUseCase(uow.comments).execute(
            comment_id,
            UpdateCommentPayload(
                comment_text=payload.comment_text,
                is_spoiler=payload.is_spoiler,
            ),
            current_user,
        )
    except NotFoundException:
        raise _no_encontrado() from None
    except NotCommentAuthorError:
        raise _no_es_autor() from None
    return _comment_out(comment)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: str,
    current_user: Principal = Depends(get_current_user),
    uow: CommentsUnitOfWork = Depends(get_uow, use_cache=True),
    _csrf=Depends(require_csrf),
):
    """Elimina comentario. Solo el autor o un admin."""
    try:
        DeleteCommentUseCase(uow.comments).execute(comment_id, current_user)
    except NotFoundException:
        raise _no_encontrado() from None
    except NotCommentAuthorError:
        raise _no_es_autor() from None
