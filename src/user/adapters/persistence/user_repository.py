"""Adaptador de salida PostgreSQL - Repositorio de usuarios"""

from src.shared.persistence.repository_base import PostgresRepository, id_value
from src.user.adapters.persistence.user_model import UserModel
from src.user.domain.models import User, UserRole
from src.user.domain.ports.out.repositories import IUserRepository, IUserWriter


def _user_model_to_domain(model: UserModel) -> User:
    return User(
        id=str(model.id) if model.id else None,
        email=model.email,
        username=model.username,
        role=UserRole(model.role),
        is_active=model.is_active,
        oauth_provider=model.oauth_provider,
        oauth_id=model.oauth_id,
        avatar_url=model.avatar_url,
    )


def _user_domain_to_model(user: User) -> UserModel:
    model = UserModel()
    user_id = id_value(user.id)
    if user_id:
        model.id = user_id
    model.email = user.email
    model.username = user.username
    model.role = user.role.value
    model.is_active = user.is_active
    model.oauth_provider = user.oauth_provider
    model.oauth_id = user.oauth_id
    model.avatar_url = user.avatar_url
    return model


class PostgresUserRepository(PostgresRepository, IUserRepository, IUserWriter):
    """Implementación PostgreSQL de IUserRepository e IUserWriter."""

    def save(self, user: User) -> User:
        model = _user_domain_to_model(user)
        self._session.add(model)
        self._persist()
        return _user_model_to_domain(model)

    def update(self, user: User) -> User:
        if not user.id:
            raise ValueError("user.id es requerido para actualizar")
        model = self._session.get(UserModel, str(user.id))
        if model is None:
            raise ValueError(f"User {user.id} no existe")
        model.email = user.email
        model.username = user.username
        model.role = user.role.value
        model.is_active = user.is_active
        model.oauth_provider = user.oauth_provider
        model.oauth_id = user.oauth_id
        model.avatar_url = user.avatar_url
        self._persist()
        return _user_model_to_domain(model)

    def find_by_id(self, user_id: str) -> User | None:
        model = self._session.get(UserModel, user_id)
        return _user_model_to_domain(model) if model else None

    def find_by_email(self, email: str) -> User | None:
        model = self._session.query(UserModel).filter(UserModel.email == email).first()
        return _user_model_to_domain(model) if model else None

    def find_by_oauth(self, provider: str, oauth_id: str) -> User | None:
        model = (
            self._session.query(UserModel)
            .filter(UserModel.oauth_provider == provider)
            .filter(UserModel.oauth_id == oauth_id)
            .first()
        )
        return _user_model_to_domain(model) if model else None

    def list_all(self) -> list[User]:
        models = self._session.query(UserModel).all()
        return [_user_model_to_domain(m) for m in models]

    def list_paginated(self, limit: int, offset: int) -> tuple[list[User], int]:
        total = self._session.query(UserModel).count()
        models = self._session.query(UserModel).offset(offset).limit(limit).all()
        return [_user_model_to_domain(m) for m in models], total
