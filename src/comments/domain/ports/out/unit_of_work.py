"""Lo que comentarios necesita de la unidad de trabajo."""

from typing import Protocol

from src.comments.domain.ports.out.repositories import ICommentRepository


class CommentsUnitOfWork(Protocol):
    @property
    def comments(self) -> ICommentRepository: ...
