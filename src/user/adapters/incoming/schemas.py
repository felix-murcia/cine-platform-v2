"""Esquemas HTTP del contexto user."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class UserBase(BaseModel):
    email: str = Field(..., min_length=1)
    username: str = Field(..., min_length=1, max_length=100)
    role: str = "user"
    is_active: bool = True
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None


class UserCreate(UserBase):
    pass


class UserUpdate(UserBase):
    email: str | None = None  # type: ignore[assignment]
    username: str | None = None  # type: ignore[assignment]


class UserOut(UserBase):
    id: UUID | None = None
    created_at: datetime | None = None
    last_login: datetime | None = None

    class Config:
        from_attributes = True


class ProfileOut(BaseModel):
    """Perfil propio, con los roles que el frontend usa para autorizar."""

    # str además de UUID: un id antiguo no debe impedir leer el propio perfil.
    id: UUID | str | None = None
    email: str
    username: str
    role: str
    roles: list[str] = Field(default_factory=list)
    is_active: bool
    oauth_provider: str | None = None
    oauth_id: str | None = None
    avatar_url: str | None = None
    created_at: datetime | None = None
    last_login: datetime | None = None

    class Config:
        from_attributes = True


class UserPage(BaseModel):
    items: list[UserOut]
    total: int


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AuthURLResponse(BaseModel):
    authorization_url: str
    state: str
