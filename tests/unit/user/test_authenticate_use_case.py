"""Un token solo autentica a un usuario existente y activo."""

from unittest.mock import Mock

import pytest
from src.shared.kernel.authentication import AuthenticationError
from src.user.application.use_cases.authenticate import AuthenticateUseCase
from src.user.domain.models import User


def _caso(payload, user=None):
    tokens, users = Mock(), Mock()
    tokens.verify_token.return_value = payload
    users.find_by_id.return_value = user
    return AuthenticateUseCase(tokens, users)


def test_devuelve_el_usuario_del_token():
    user = User(username="ana")

    assert _caso({"sub": "u1"}, user).authenticate("t") is user


@pytest.mark.parametrize(
    ("payload", "user", "motivo"),
    [
        (None, None, "Token invalido o expirado"),
        ({"sub": "u1"}, None, "Usuario no encontrado"),
        ({"sub": "u1"}, User(is_active=False), "Usuario inactivo"),
    ],
)
def test_rechaza_con_su_motivo(payload, user, motivo):
    with pytest.raises(AuthenticationError, match=motivo):
        _caso(payload, user).authenticate("t")
