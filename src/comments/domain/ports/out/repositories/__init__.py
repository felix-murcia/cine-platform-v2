"""Puertos de salida - Repositorio de comentarios"""

from typing import List, Optional

from src.comments.domain.models import Comment


class ICommentRepository:
    """Puerto para persistencia de comentarios"""

    def find_by_id(self, comment_id: str) -> Comment | None: ...

    def find_by_movie(
        self, movie_id: str, limit: int, offset: int
    ) -> list[Comment]: ...

    def count_by_movie(self, movie_id: str) -> int: ...

    def save(self, comment: Comment) -> Comment: ...

    def update(self, comment: Comment) -> Comment: ...

    def delete(self, comment_id: str) -> bool: ...
