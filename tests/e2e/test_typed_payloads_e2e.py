"""Payloads con esquema y respuesta explícita del perfil (M-13, M-17)."""

import pytest
from src.administration.adapters.incoming import admin
from src.player.adapters.incoming import cast
from src.proposals.adapters.incoming import proposals
from src.user.adapters.incoming import user
from src.shared.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)
from src.bootstrap.deps import get_session
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.user.domain.models import User, UserRole


@pytest.fixture
def app():
    application = FastAPI()
    for module in (cast, admin, proposals, user):
        application.include_router(module.router)
    application.dependency_overrides = {
        require_admin: lambda: None,
        require_csrf: lambda: None,
        get_session: lambda: None,
        get_current_user: lambda: User(
            id="11111111-1111-1111-1111-111111111111",
            email="u@test.c",
            username="u",
            role=UserRole.ADMIN,
            roles=["ROLE_ADMIN"],
        ),
    }
    return application


def _body_schema(app, method, suffix):
    spec = app.openapi()
    [path] = [p for p in spec["paths"] if p.endswith(suffix)]
    schema = spec["paths"][path][method]["requestBody"]["content"][
        "application/json"
    ]["schema"]
    return spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]]


@pytest.mark.parametrize(
    "method, suffix, fields",
    [
        ("post", "/cast/play", {"av_control_url", "stream_url", "title"}),
        ("post", "/chromecast/play", {"host", "port", "stream_url", "title"}),
        ("put", "/propuestas/{propuesta_id}", {"estado", "notas_admin"}),
    ],
)
def test_cada_cuerpo_tiene_esquema(app, method, suffix, fields):
    assert set(_body_schema(app, method, suffix)["properties"]) == fields


@pytest.mark.parametrize(
    "suffix, body",
    [
        ("/cast/play", {}),
        ("/cast/play", {"av_control_url": "", "stream_url": "http://s"}),
        ("/cast/play", {"av_control_url": "http://a", "stream_url": 5}),
        ("/chromecast/play", {"host": "h"}),
        ("/chromecast/play", {"host": "h", "stream_url": "s", "port": "x"}),
    ],
)
def test_cuerpo_invalido_es_422(app, suffix, body):
    [path] = [p for p in app.openapi()["paths"] if p.endswith(suffix)]

    assert TestClient(app).post(path, json=body).status_code == 422


def test_el_perfil_solo_expone_los_campos_declarados(app):
    [path] = [p for p in app.openapi()["paths"] if p.endswith("/auth/me")]

    data = TestClient(app).get(path).json()

    assert set(data) == {
        "id",
        "email",
        "username",
        "role",
        "roles",
        "is_active",
        "oauth_provider",
        "oauth_id",
        "avatar_url",
        "created_at",
        "last_login",
    }
    assert data["role"] == "admin"
    assert data["roles"] == ["ROLE_ADMIN"]
