"""Tokens de una sesión de Cine Platform."""

from dataclasses import dataclass

from src.user.domain.models import User
from src.user.domain.ports.out.services import IJWTService


@dataclass(frozen=True)
class SessionTokens:
    access_token: str
    refresh_token: str


def sign_access_token(signer: IJWTService, user: User, roles: list[str]) -> str:
    return signer.sign_token(
        {
            "sub": str(user.id),
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "role": user.role.value,
            "roles": roles,
        }
    )
