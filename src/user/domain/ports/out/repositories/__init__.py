"""Puertos de salida - Repositorios de usuario"""

from typing import List, Optional, Tuple

from src.user.domain.models import User


class IUserRepository:
    """Puerto para lectura de usuarios"""

    def find_by_email(self, email: str) -> User | None: ...

    def find_by_id(self, user_id: str) -> User | None: ...

    def find_by_oauth(self, provider: str, oauth_id: str) -> User | None: ...

    def list_paginated(self, limit: int, offset: int) -> tuple[list[User], int]: ...


class IUserWriter:
    """Puerto para escritura de usuarios"""

    def save(self, user: User) -> User: ...

    def update(self, user: User) -> User: ...
