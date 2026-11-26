"""Puertos de salida - Repositorio de comentarios"""

from abc import ABC, abstractmethod

from src.comments.domain.models import Comment


class ICommentRepository(ABC):
    """Puerto para persistencia de comentarios"""

    @abstractmethod
    def find_by_id(self, comment_id: str) -> Comment | None: ...

    @abstractmethod
    def find_by_movie(
        self, movie_id: str, limit: int, offset: int
    ) -> list[Comment]: ...

    @abstractmethod
    def count_by_movie(self, movie_id: str) -> int: ...

    @abstractmethod
    def save(self, comment: Comment) -> Comment: ...

    @abstractmethod
    def update(self, comment: Comment) -> Comment: ...

    @abstractmethod
    def delete(self, comment_id: str) -> bool: ...
