"""Cerrar sesión revoca el token del proveedor OAuth2 (hallazgo 28)."""

from unittest.mock import patch
from uuid import uuid4

import pytest

USERS = "src.user.adapters.incoming.user"
AUTH = "/api/v1/users/auth"
COOKIE = "cine_provider_token"


def _login(client, oauth, tokens):
    sub = uuid4().hex
    oauth.exchange_code_for_token.return_value = tokens
    oauth.get_userinfo.return_value = {"sub": sub, "email": f"{sub}@test.c"}
    client.cookies.clear()
    return client.get(
        f"{AUTH}/callback",
        params={"code": "c", "state": "s"},
        headers={"cookie": "cv_s=verifier"},
    )


def _logout(client, token):
    return client.post(f"{AUTH}/logout", headers={"cookie": f"{COOKIE}={token}"})


@pytest.mark.parametrize(
    "tokens,esperado",
    [
        ({"access_token": "acc", "refresh_token": "ref"}, "ref"),
        ({"access_token": "acc"}, "acc"),
    ],
)
def test_login_guarda_el_token_revocable(client, tokens, esperado):
    with patch(f"{USERS}.oauth2_client") as factory:
        response = _login(client, factory.return_value, tokens)

    cookie = next(
        c
        for c in response.headers.get_list("set-cookie")
        if c.startswith(f"{COOKIE}=")
    )
    assert cookie.startswith(f"{COOKIE}={esperado};")
    assert "HttpOnly" in cookie
    assert f"Path={AUTH}" in cookie


@pytest.mark.parametrize("revocado", [True, False])
def test_logout_revoca_y_siempre_cierra_la_sesion(client, revocado, caplog):
    client.cookies.clear()
    with patch(f"{USERS}.oauth2_client") as factory:
        factory.return_value.revoke_token.return_value = revocado
        response = _logout(client, "ref")

    factory.return_value.revoke_token.assert_called_once_with("ref")
    assert response.status_code == 204
    assert f'{COOKIE}=""' in response.headers["set-cookie"]
    assert ("sigue vigente" in caplog.text) is not revocado
