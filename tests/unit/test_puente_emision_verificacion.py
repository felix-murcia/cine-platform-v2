"""Tests de puente emisión → verificación (Sprint A Fase 1).

Verifica que un token emitido por `JWTService.sign_token` (el que usa
`GET /auth/callback`) sea aceptado por `get_current_user`, y que un token
sin `iss`/`aud` (simulando token viejo) sea rechazado.

Usa `JWTService` real, `AuthService` real y `get_current_user` real.
Sin mocks de `JWTService`.
"""
import jwt
import pytest
from fastapi import HTTPException, status

from src.shared.adapters.incoming.auth_deps import get_current_user
from src.user.application.use_cases.authenticate import AuthenticateUseCase
from src.user.adapters.outgoing.auth_service import AuthService
from src.user.adapters.outgoing.jwt_service import JWTService
from src.shared.config import SECRET_KEY
from src.user.domain.models import User, UserRole


class FakeUserRepository:
    """Repositorio de usuarios en memoria para el test de puente."""

    def __init__(self, users_by_id=None):
        self._users_by_id = users_by_id or {}

    def find_by_id(self, user_id: str):
        return self._users_by_id.get(user_id)

    def find_by_email(self, email: str):
        return None

    def find_by_oauth(self, provider: str, oauth_id: str):
        return None

    def list_paginated(self, limit: int, offset: int):
        return [], 0


class FakeUoW:
    """Unit of Work en memoria para tests de puente."""

    def __init__(self, user_repo):
        self.users = user_repo

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def flush(self) -> None:
        pass


class TestPuenteEmisionVerificacion:
    """Un token emitido por JWTService pasa por get_current_user."""

    def setup_method(self):
        self.jwt_service = JWTService(secret_key=SECRET_KEY)
        self.auth_service = AuthService(self.jwt_service)
        self.user = User(
            id="u1",
            email="ana@example.com",
            username="ana",
            role=UserRole.USER,
            roles=["ROLE_USER"],
            is_active=True,
        )
        self.user_repo = FakeUserRepository({"u1": self.user})
        self.fake_uow = FakeUoW(self.user_repo)

    def _request_with_cookie(self, token):
        import types

        return types.SimpleNamespace(cookies={"cine_access_token": token})

    def _token_con_claims(self, **claims):
        """Firma un token con JWTService real, como lo haría /auth/callback."""
        payload = {"sub": "u1", "iss": "cine-platform", "aud": "cine-platform-api"}
        payload.update(claims)
        return self.jwt_service.sign_token(payload)

    def _llamar_dependencia(self, token):
        return get_current_user(
            request=self._request_with_cookie(token),
            authorization=None,
            authenticator=AuthenticateUseCase(self.auth_service, self.fake_uow.users),
        )

    def test_token_emitido_por_sign_token_pasa_get_current_user(self):
        """Token con iss y aud válidos devuelve el usuario."""
        token = self._token_con_claims()
        usuario = self._llamar_dependencia(token)

        assert isinstance(usuario, User)
        assert usuario.id == "u1"
        assert usuario.email == "ana@example.com"
        assert usuario.roles == ["ROLE_USER"]

    def test_token_sin_iss_ni_aud_es_rechazado_401(self):
        """Token viejo (sin iss/aud) es rechazado con 401."""
        token_viejo = jwt.encode(
            {"sub": "u1", "exp": 9999999999},
            SECRET_KEY,
            algorithm="HS256",
        )
        with pytest.raises(HTTPException) as exc:
            self._llamar_dependencia(token_viejo)

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_con_iss_correcto_pero_aud_incorrecto_es_401(self):
        """iss correcto pero aud de otro servicio → 401."""
        token = self._token_con_claims(aud="otro-servicio")
        with pytest.raises(HTTPException) as exc:
            self._llamar_dependencia(token)

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_con_aud_correcto_pero_iss_incorrecto_es_401(self):
        """aud correcto pero iss de otro servicio → 401."""
        token = self._token_con_claims(iss="otro-servicio")
        with pytest.raises(HTTPException) as exc:
            self._llamar_dependencia(token)

        assert exc.value.status_code == status.HTTP_401_UNAUTHORIZED
