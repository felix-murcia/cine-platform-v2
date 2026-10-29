"""Tests para Fase 2 de Sprint A: Swagger conoce la autenticación HTTPBearer.

Verifica que `/openapi.json` declara el esquema de seguridad `BearerAuth`
(tipo http, scheme bearer) para que el botón "Authorize" aparezca en /docs.

No toca rutas de negocio, ni get_current_user, ni cookies.
"""
from fastapi.testclient import TestClient

from server import app


class TestOpenAPIBearer:
    """OpenAPI declara HTTPBearer."""

    def setup_method(self):
        self.client = TestClient(app)

    def test_openapi_tiene_scheme_bearer_auth(self):
        """El openapi declara un securityScheme BearerAuth."""
        resp = self.client.get("/openapi.json")
        assert resp.status_code == 200, resp.text
        schemas = resp.json()["components"]["securitySchemes"]
        assert "BearerAuth" in schemas
        scheme = schemas["BearerAuth"]
        assert scheme["type"] == "http"
        assert scheme["scheme"] == "bearer"

    def test_openapi_requiere_bearer_globalmente(self):
        """El openapi exige BearerAuth como seguridad global."""
        resp = self.client.get("/openapi.json")
        assert resp.status_code == 200, resp.text
        seguridad = resp.json().get("security", [])
        assert any("BearerAuth" in s for s in seguridad)
