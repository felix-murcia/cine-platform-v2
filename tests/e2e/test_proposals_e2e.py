"""Propuestas: recorrido del usuario y del administrador por la API."""

import pytest

from server import app
from src.shared.config import COOKIE_NAME
from src.shared.adapters.incoming import auth_deps
from src.user.domain.models import User, UserRole

URL = "/api/v1/proposals"
ADMIN_URL = "/api/v1/admin/propuestas"


def _como(user_id, role=UserRole.USER):
    user = User(
        id=user_id,
        email=f"{user_id}@test.c",
        username=user_id,
        role=role,
        roles=["ROLE_ADMIN"] if role == UserRole.ADMIN else ["ROLE_USER"],
        is_active=True,
    )
    app.dependency_overrides[auth_deps.get_current_user] = lambda: user


@pytest.fixture
def api(client):
    yield client
    app.dependency_overrides.clear()


def test_proponer_gestionar_y_borrar(api):
    _como("ana")
    response = api.post(URL, json={"titulos": [" Dune ", ""]})
    assert response.json() == {"success": True, "created": 1}
    [item] = api.get(URL).json()["items"]
    assert (item["titulo"], item["estado"], item["username"]) == (
        "Dune",
        "pendiente",
        "ana",
    )
    assert api.delete(f"{URL}/{item['id']}").status_code == 403

    _como("eva")
    assert api.get(URL).json()["items"] == []
    assert api.delete(f"{URL}/{item['id']}").status_code == 404

    _como("jefe", UserRole.ADMIN)
    assert api.get(ADMIN_URL).json()["items"][0]["username"] == "ana"
    unknown = api.put(f"{ADMIN_URL}/{item['id']}", json={"estado": "aprobado"})
    assert unknown.status_code == 422
    updated = api.put(
        f"{ADMIN_URL}/{item['id']}",
        json={"estado": "añadida", "notas_admin": "Ya está"},
    )
    assert (updated.json()["estado"], updated.json()["notas_admin"]) == (
        "añadida",
        "Ya está",
    )

    _como("ana")
    assert api.delete(f"{URL}/{item['id']}").status_code == 204
    assert api.get(URL).json()["items"] == []


def test_el_administrador_borra_cualquiera(api):
    _como("ana")
    api.post(URL, json={"titulos": ["Heat"]})
    _como("jefe", UserRole.ADMIN)
    [item] = api.get(ADMIN_URL).json()["items"]

    assert api.delete(f"{ADMIN_URL}/{item['id']}").status_code == 204
    assert api.delete(f"{ADMIN_URL}/{item['id']}").status_code == 404


def test_sin_titulos_es_422(api):
    _como("ana")

    assert api.post(URL, json={"titulos": ["  "]}).status_code == 422


def test_requiere_sesion(api):
    assert api.get(URL).status_code == 401
    assert api.post(URL, json={"titulos": ["Dune"]}).status_code == 401


@pytest.mark.parametrize("method, path", [("post", URL), ("delete", f"{URL}/x")])
def test_con_cookie_exige_csrf(api, method, path):
    _como("ana")
    api.cookies.set(COOKIE_NAME, "sesion")

    response = api.request(method, path, json={"titulos": ["Dune"]})

    assert (response.status_code, response.json()["detail"]) == (
        403,
        "Token CSRF requerido",
    )
