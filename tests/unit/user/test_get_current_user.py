"""Tests TDD para Fase 1 - get_current_user (identificación de usuario).

Cubre la dependencia FastAPI que resuelve el usuario autenticado a partir de
la cookie httpOnly o, como fallback, la cabecera Authorization: Bearer.
"""
import types
from unittest.mock import Mock

import pytest
from fastapi import HTTPException, status

from src.user.domain.models import User, UserRole
from src.user.domain.ports.out.repositories import IUserRepository
from src.user.domain.ports.out.services import IAuthService

from src.shared.adapters.incoming.auth_deps import get_current_user
from src.user.application.use_cases.authenticate import AuthenticateUseCase


class FakeUserRepository:
    """Repositorio de usuarios en memoria para tests de get_current_user."""

    def __init__(self, users_by_id=None):
        self._users_by_id = users_by_id or {}
        self.find_by_id_called = False

    def find_by_id(self, user_id: str):
        self.find_by_id_called = True
        return self._users_by_id.get(user_id)

    def find_by_email(self, email: str):
        return None

    def find_by_oauth(self, provider: str, oauth_id: str):
        return None

    def list_paginated(self, limit: int, offset: int):
        return [], 0


class FakeUoW:
    """Unit of Work en memoria para tests de get_current_user."""

    def __init__(self, user_repo):
        self.users = user_repo

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class TestGetCurrentUser:
    """get_current_user - identificacion del usuario autenticado."""

    def setup_method(self):
        self.auth_service = Mock(spec=IAuthService)
        self.user_repo = FakeUserRepository()
        self.fake_uow = FakeUoW(self.user_repo)
        self.active_user = User(
            id="u1",
            email="ana@example.com",
            username="ana",
            role=UserRole.USER,
            roles=["ROLE_USER"],
            is_active=True,
        )
        self.admin_user = User(
            id="u2",
            email="luis@example.com",
            username="luis",
            role=UserRole.ADMIN,
            roles=["ROLE_ADMIN"],
            is_active=True,
        )
        self.inactive_user = User(
            id="u3",
            email="inactivo@example.com",
            username="inactivo",
            role=UserRole.USER,
            roles=["ROLE_USER"],
            is_active=False,
        )
        self.user_repo._users_by_id = {
            "u1": self.active_user,
            "u2": self.admin_user,
            "u3": self.inactive_user,
        }

    def _request_with_cookie(self, token):
        return types.SimpleNamespace(cookies={"cine_access_token": token})

    def _request_without_cookie(self):
        return types.SimpleNamespace(cookies={})

    def _valid_payload(self, sub="u1"):
        return {
            "sub": sub,
            "iss": "cine-platform",
            "aud": "cine-platform-api",
            "email": "ana@example.com",
            "roles": ["ROLE_USER"],
        }

    def _make_dependency(self):
        return get_current_user

    # --- Caso 1: cookie valida -> usuario --------------------------------

    def test_cookie_valida_retorna_usuario(self):
        """Cookie valida resuelve al usuario activo (prioridad de cookie)."""
        self.auth_service.verify_token.return_value = self._valid_payload("u1")
        dep = self._make_dependency()

        usuario = dep(
            request=self._request_with_cookie("cookie-valida"),
            authorization=None,
            authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
        )

        assert isinstance(usuario, User)
        assert usuario.id == "u1"
        assert usuario.email == "ana@example.com"
        assert usuario.roles == ["ROLE_USER"]
        assert usuario.is_active is True
        self.auth_service.verify_token.assert_called_once_with("cookie-valida")

    # --- Caso 2: cookie invalida -> 401 ---------------------------------

    def test_cookie_invalida_retorna_401(self):
        """Cookie invalida produce 401 sin consultar el repositorio."""
        self.auth_service.verify_token.return_value = None
        dep = self._make_dependency()

        with pytest.raises(HTTPException) as exc:
            dep(
                request=self._request_with_cookie("cookie-invalida"),
                authorization=None,
                authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
            )

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        assert self.user_repo.find_by_id_called is False

    # --- Caso 3: sin cookie + Bearer valido -> usuario -------------------

    def test_sin_cookie_con_bearer_valido_retorna_usuario(self):
        """Ausente la cookie, la cabecera Bearer resuelve al usuario."""
        self.auth_service.verify_token.return_value = self._valid_payload("u2")
        dep = self._make_dependency()

        usuario = dep(
            request=self._request_without_cookie(),
            authorization="Bearer bearer-valido",
            authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
        )

        assert isinstance(usuario, User)
        assert usuario.id == "u2"
        assert usuario.email == "luis@example.com"
        assert usuario.is_admin() is True
        self.auth_service.verify_token.assert_called_once_with("bearer-valido")

    # --- Caso 4: cookie invalida + Bearer valido -> 401 ------------------

    def test_cookie_invalida_sobre_bearer_valido_es_401(self):
        """La cookie invalida tiene prioridad: no cae al Bearer, es 401."""
        self.auth_service.verify_token.return_value = None
        dep = self._make_dependency()

        with pytest.raises(HTTPException) as exc:
            dep(
                request=self._request_with_cookie("cookie-invalida"),
                authorization="Bearer bearer-valido",
                authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
            )

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        self.auth_service.verify_token.assert_called_once_with("cookie-invalida")
        assert self.user_repo.find_by_id_called is False

    # --- Caso 5: sin cookie y sin Bearer -> 401 --------------------------

    def test_sin_cookie_ni_bearer_retorna_401(self):
        """No hay credencial: 401 sin tocar auth service ni repositorio."""
        dep = self._make_dependency()

        with pytest.raises(HTTPException) as exc:
            dep(
                request=self._request_without_cookie(),
                authorization=None,
                authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
            )

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
        self.auth_service.verify_token.assert_not_called()
        assert self.user_repo.find_by_id_called is False

    # --- Caso 6: usuario inexistente -> 401 ------------------------------

    def test_usuario_inexistente_retorna_401(self):
        """Token valido pero usuario no encontrado en repositorio: 401."""
        self.auth_service.verify_token.return_value = self._valid_payload("u99")
        dep = self._make_dependency()

        with pytest.raises(HTTPException) as exc:
            dep(
                request=self._request_with_cookie("cookie-valida"),
                authorization=None,
                authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
            )

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED

    # --- Caso 7: usuario inactivo -> 401 ---------------------------------

    def test_usuario_inactivo_retorna_401(self):
        """Token valido pero usuario inactivo: 401."""
        self.auth_service.verify_token.return_value = self._valid_payload("u3")
        dep = self._make_dependency()

        with pytest.raises(HTTPException) as exc:
            dep(
                request=self._request_with_cookie("cookie-valida"),
                authorization=None,
                authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
            )

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
