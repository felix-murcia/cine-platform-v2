"""El mock OAuth2 de E2E identifica al usuario por la cabecera (hallazgo 85)."""

from fastapi.testclient import TestClient

from tests.e2e.oauth2_mock import app


def test_userinfo_devuelve_el_perfil_del_bearer():
    response = TestClient(app).get(
        "/oauth2/userinfo",
        headers={"Authorization": "Bearer oauth-access-token-e2e-oauth-admin"},
    )

    assert response.json()["username"] == "admin"
