"""Borrado de los comentarios de un contenido."""

from src.comments.adapters.persistence.comment_model import CommentModel
from src.shared.kernel.media_references import IMediaReferencePurger
from src.shared.kernel.media_type import MediaType
from src.shared.persistence.repository_base import PostgresRepository


class PostgresCommentPurger(PostgresRepository, IMediaReferencePurger):
    def purge(self, media_type: MediaType, media_id: str) -> None:
        if media_type is not MediaType.MOVIE:
            return
        self._session.query(CommentModel).filter(
            CommentModel.movie_id == media_id
        ).delete()
