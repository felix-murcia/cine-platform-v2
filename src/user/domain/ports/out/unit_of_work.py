"""Lo que usuarios necesita de la unidad de trabajo."""

from typing import Protocol

from src.user.domain.ports.out.repositories import IUserStore
from src.user.domain.ports.out.repositories.refresh_token import (
    IRefreshTokenRepository,
)


class UserUnitOfWork(Protocol):
    @property
    def users(self) -> IUserStore: ...

    @property
    def refresh_tokens(self) -> IRefreshTokenRepository: ...
