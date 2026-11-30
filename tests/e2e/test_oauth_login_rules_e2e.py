"""A-02 y A-03: reglas del login OAuth (ADR-021)."""

import base64
from unittest.mock import patch

import pytest
from src.bootstrap.container import new_session
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.config import COOKIE_NAME, PUBLIC_FRONTEND_URL
from src.user.domain.models import User, UserRole

CALLBACK = "/api/v1/users/auth/callback"
USERS = "src.user.adapters.incoming.user"


def _crear(oauth_id: str, **campos) -> None:
    session = new_session()
    uow = SqlAlchemyUnitOfWork(session)
    uow.users.save(
        User(
            email=f"{oauth_id}@test.c",
            username=oauth_id,
            oauth_provider="oauth2",
            oauth_id=oauth_id,
            **campos,
        )
    )
    uow.commit()
    session.close()


def _rol(oauth_id: str) -> UserRole:
    session = new_session()
    try:
        return (
            SqlAlchemyUnitOfWork(session).users.find_by_oauth("oauth2", oauth_id).role
        )
    finally:
        session.close()


def _login(client, oauth_id, roles, access_token="t", userinfo=None):
    client.cookies.clear()
    with patch(f"{USERS}.oauth2_client") as oauth:
        oauth.return_value.exchange_code_for_token.return_value = {
            "access_token": access_token
        }
        oauth.return_value.get_userinfo.return_value = {
            "sub": oauth_id,
            **(userinfo or {"roles": roles}),
        }
        return client.get(
            CALLBACK,
            params={"code": "c", "state": "s"},
            headers={"cookie": "cv_s=verifier"},
            follow_redirects=False,
        )


def _assert_vuelve_al_login(response, error: str) -> None:
    assert response.status_code == 303, response.text
    assert response.headers["location"] == f"{PUBLIC_FRONTEND_URL}/login?error={error}"
    assert COOKIE_NAME not in response.headers.get("set-cookie", "")


@pytest.mark.parametrize(
    "oauth_id,roles,esperado",
    [
        ("a1", ["ROLE_USER"], UserRole.USER),
        ("a2", ["ROLE_ADMIN"], UserRole.ADMIN),
    ],
)
def test_oauth_decide_el_rol_admin(client, oauth_id, roles, esperado):
    _crear(oauth_id, role=UserRole.ADMIN)

    assert _login(client, oauth_id, roles).status_code == 200
    assert _rol(oauth_id) == esperado


def test_usuario_inactivo_no_obtiene_sesion(client):
    _crear("i1", is_active=False)

    response = _login(client, "i1", ["ROLE_USER"])

    _assert_vuelve_al_login(response, "inactive")


def test_login_url_no_expone_el_code_verifier(client):
    with patch(f"{USERS}.LoginOAuth2UseCase") as use_case:
        use_case.return_value.execute.return_value = {
            "authorization_url": "u",
            "code_verifier": "secreto",
            "state": "s",
        }
        response = client.post("/api/v1/users/auth/login-url")

    assert response.json() == {"authorization_url": "u", "state": "s"}
    assert "cv_s=secreto" in response.headers["set-cookie"]


def test_no_existe_el_intercambio_alternativo_sin_state(client):
    response = client.post(
        "/api/v1/users/auth/token", params={"code": "c", "code_verifier": "v"}
    )

    assert response.status_code in (404, 405)


def test_rol_admin_sin_prefijo_se_respeta(client):
    _crear("a3", role=UserRole.ADMIN)

    _login(client, "a3", ["admin"])

    assert _rol("a3") == UserRole.ADMIN


def test_admin_declarado_solo_en_el_access_token_se_respeta(client):
    _crear("a4", role=UserRole.ADMIN)
    claims = base64.urlsafe_b64encode(b'{"authorities": ["ROLE_ADMIN"]}').decode()

    _login(client, "a4", [], access_token=f"h.{claims}.s", userinfo={"scope": "openid"})

    assert _rol("a4") == UserRole.ADMIN


def test_alta_sin_email_del_proveedor_se_rechaza(client):
    response = _login(client, "sin-email", ["ROLE_USER"])

    _assert_vuelve_al_login(response, "login_failed")


def test_fallo_del_canje_vuelve_al_login(client):
    with patch(f"{USERS}.oauth2_client") as oauth:
        oauth.return_value.exchange_code_for_token.return_value = None
        response = client.get(
            CALLBACK,
            params={"code": "c", "state": "s"},
            headers={"cookie": "cv_s=verifier"},
            follow_redirects=False,
        )

    _assert_vuelve_al_login(response, "login_failed")


@pytest.mark.parametrize(
    "params", [{"state": "s"}, {"code": "c", "state": "s"}, {"code": "c"}]
)
def test_retorno_incompleto_o_caducado_vuelve_al_login(client, params):
    client.cookies.clear()

    response = client.get(CALLBACK, params=params, follow_redirects=False)

    _assert_vuelve_al_login(response, "login_failed")
