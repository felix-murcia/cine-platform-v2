"""Puertos de salida - Repositorios de usuario"""

from abc import ABC, abstractmethod

from src.user.domain.models import User


class IUserRepository(ABC):
    """Puerto para lectura de usuarios"""

    @abstractmethod
    def find_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def find_by_id(self, user_id: str) -> User | None: ...

    @abstractmethod
    def find_by_oauth(self, provider: str, oauth_id: str) -> User | None: ...

    @abstractmethod
    def list_paginated(self, limit: int, offset: int) -> tuple[list[User], int]: ...


class IUserWriter(ABC):
    """Puerto para escritura de usuarios"""

    @abstractmethod
    def save(self, user: User) -> User: ...

    @abstractmethod
    def update(self, user: User) -> User: ...


class IUserStore(IUserRepository, IUserWriter):
    """Lectura y escritura de usuarios."""
