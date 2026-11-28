"""Adaptador de salida PostgreSQL - Repositorio de comentarios"""

from uuid import UUID

from sqlalchemy.orm.attributes import flag_modified

from src.comments.adapters.persistence.comment_model import CommentModel
from src.comments.domain.models import Comment
from src.comments.domain.ports.out.repositories import ICommentRepository
from src.shared.persistence.repository_base import PostgresRepository, id_value


def _comment_model_to_domain(model: CommentModel) -> Comment:
    return Comment(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        username=model.username,
        avatar_url=model.avatar_url,
        movie_id=UUID(model.movie_id),
        movie_title=model.movie_title,
        tmdb_id=model.tmdb_id,
        comment_text=model.comment_text,
        parent_comment_id=UUID(model.parent_comment_id)
        if model.parent_comment_id
        else None,
        is_spoiler=model.is_spoiler,
        is_edited=model.is_edited,
        replies_count=model.replies_count,
        hidden_reason=model.hidden_reason,
        created_at=model.created_at,
        updated_at=model.updated_at,
        likes_count=model.likes_count,
        is_reported=model.is_reported,
        is_hidden=model.is_hidden,
    )


def _comment_domain_to_model(comment: Comment) -> CommentModel:
    model = CommentModel()
    comment_id = id_value(comment.id)
    if comment_id:
        model.id = comment_id
    model.user_id = str(comment.user_id)
    model.username = comment.username
    model.avatar_url = comment.avatar_url
    model.movie_id = str(comment.movie_id)
    model.movie_title = comment.movie_title
    model.tmdb_id = comment.tmdb_id
    model.comment_text = comment.comment_text
    if comment.parent_comment_id:
        model.parent_comment_id = str(comment.parent_comment_id)
    model.is_spoiler = comment.is_spoiler
    model.likes_count = comment.likes_count
    model.is_reported = comment.is_reported
    model.is_hidden = comment.is_hidden
    return model


class PostgresCommentRepository(PostgresRepository, ICommentRepository):
    """Implementación PostgreSQL de ICommentRepository."""

    def save(self, comment: Comment) -> Comment:
        model = _comment_domain_to_model(comment)
        self._session.add(model)
        self._session.flush()
        self._refresh_replies_count(model.parent_comment_id)
        self._persist()
        return _comment_model_to_domain(model)

    def find_by_id(self, comment_id: str) -> Comment | None:
        model = self._session.get(CommentModel, comment_id)
        return _comment_model_to_domain(model) if model else None

    def find_by_movie(self, movie_id: str, limit: int, offset: int) -> list[Comment]:
        models = (
            self._session.query(CommentModel)
            .filter(CommentModel.movie_id == movie_id)
            .filter(CommentModel.parent_comment_id.is_(None))
            .order_by(CommentModel.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [_comment_model_to_domain(m) for m in models]

    def count_by_movie(self, movie_id: str) -> int:
        return (
            self._session.query(CommentModel)
            .filter(CommentModel.movie_id == movie_id)
            .filter(CommentModel.parent_comment_id.is_(None))
            .count()
        )

    def update(self, comment: Comment) -> Comment:
        model = self._session.get(CommentModel, str(comment.id))
        if model is None:
            raise ValueError(f"Comment {comment.id} no existe")
        model.comment_text = comment.comment_text
        model.is_spoiler = comment.is_spoiler
        model.is_edited = True
        self._persist()
        return _comment_model_to_domain(model)

    def delete(self, comment_id: str) -> bool:
        model = self._session.get(CommentModel, comment_id)
        if model is None:
            return False
        parent_id = model.parent_comment_id
        self._session.query(CommentModel).filter(
            CommentModel.id.in_(self._thread_ids(comment_id))
        ).delete()
        self._refresh_replies_count(parent_id)
        self._persist()
        return True

    def _thread_ids(self, comment_id: str) -> list[str]:
        """El comentario y todas sus respuestas, a cualquier profundidad."""
        ids = level = [comment_id]
        while level:
            level = [
                row.id
                for row in self._session.query(CommentModel.id).filter(
                    CommentModel.parent_comment_id.in_(level)
                )
            ]
            ids = ids + level
        return ids

    def _refresh_replies_count(self, parent_id: str | None) -> None:
        if not parent_id:
            return
        # El bloqueo del padre serializa respuestas concurrentes antes de contar.
        parent = self._session.get(CommentModel, parent_id, with_for_update=True)
        if parent is not None:
            parent.replies_count = (
                self._session.query(CommentModel)
                .filter(CommentModel.parent_comment_id == parent_id)
                .count()
            )
            # Contar respuestas no es editar el comentario.
            flag_modified(parent, "updated_at")
