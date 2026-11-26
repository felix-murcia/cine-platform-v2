"""C-03: toda ruta es publica de forma explicita o exige autenticacion."""

import pytest
from adapters.incoming.api.v1 import auth_deps
from fastapi.routing import APIRoute
from server import app

PUBLIC_ROUTES = {
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/metrics"),
    ("GET", "/api/v1/catalog/movies"),
    ("GET", "/api/v1/catalog/movies/recent"),
    ("GET", "/api/v1/catalog/movies/by-genre"),
    ("GET", "/api/v1/catalog/movies/search"),
    ("GET", "/api/v1/catalog/movies/filter"),
    ("GET", "/api/v1/catalog/movies/{movie_id}"),
    ("GET", "/api/v1/catalog/movies/{movie_id}/poster"),
    ("GET", "/api/v1/catalog/series"),
    ("GET", "/api/v1/catalog/series/by-genre"),
    ("GET", "/api/v1/catalog/series/search"),
    ("GET", "/api/v1/catalog/series/{serie_id}"),
    ("GET", "/api/v1/comments/movie/{movie_id}"),
    ("GET", "/api/v1/comments/{comment_id}"),
    ("GET", "/api/v1/search"),  # include_torrents exige admin
    ("POST", "/api/v1/users/auth/login-url"),
    ("GET", "/api/v1/users/auth/callback"),
    ("POST", "/api/v1/users/auth/token"),
    ("POST", "/api/v1/users/auth/refresh"),
    ("POST", "/api/v1/users/auth/logout"),
    # Autorizadas por token de stream dentro del handler.
    ("GET", "/api/v1/stream/{media_type}/{media_id}"),
    ("GET", "/api/v1/stream/{media_type}/{media_id}/subtitles"),
    ("POST", "/api/v1/stream/{media_type}/{media_id}/subtitles/auto-sync"),
}
ADMIN_PREFIXES = (
    "/api/v1/admin",
    "/api/v1/optimizer",
    "/api/v1/optimization-history",
    "/api/v1/downloads",
    "/api/v1/search/",
)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

ROUTES = [
    (method, route.path, route)
    for route in app.routes
    if isinstance(route, APIRoute)
    for method in route.methods
]
PRIVATE = [r for r in ROUTES if r[:2] not in PUBLIC_ROUTES]


def _dependencies(dependant):
    for sub in dependant.dependencies:
        yield sub.call
        yield from _dependencies(sub)


@pytest.mark.parametrize("method,path,route", PRIVATE, ids=lambda v: str(v)[:60])
def test_ruta_no_publica_exige_credenciales(method, path, route):
    calls = set(_dependencies(route.dependant))

    assert auth_deps.get_current_user in calls
    if path.startswith(ADMIN_PREFIXES):
        assert auth_deps.require_admin in calls
    if method not in SAFE_METHODS:
        assert auth_deps.require_csrf in calls


def test_la_lista_publica_no_tiene_rutas_inexistentes():
    assert PUBLIC_ROUTES <= {r[:2] for r in ROUTES}


def test_csrf_no_se_exige_en_lecturas():
    class Lectura:
        method = "GET"
        cookies = {auth_deps.COOKIE_NAME: "sesion"}
        headers: dict = {}

    assert auth_deps.require_csrf(Lectura()) is None


def test_busqueda_con_torrents_exige_sesion(client):
    response = client.get("/api/v1/search", params={"q": "x", "include_torrents": True})

    assert response.status_code == 401


def test_busqueda_de_catalogo_sigue_siendo_publica(client):
    assert client.get("/api/v1/search", params={"q": "x"}).status_code == 200
