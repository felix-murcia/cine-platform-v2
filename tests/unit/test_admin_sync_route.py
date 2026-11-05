"""Contrato de la ruta de sincronización del catálogo.

Regresión: el router de administración declaró `prefix="/api/v1"` mientras el
router agregador de v1 ya lo aportaba, produciendo '/api/v1/api/v1/admin/sync'
y un 404 en el frontend. La ruta canónica es '/api/v1/admin/sync'.
"""
from server import app

ADMIN_SYNC_PATH = "/api/v1/admin/sync"


def _paths() -> list[str]:
    # app.openapi() resuelve los routers incluidos (FastAPI diferidos).
    return list(app.openapi()["paths"].keys())


def test_admin_sync_route_uses_canonical_path() -> None:
    assert ADMIN_SYNC_PATH in _paths()


def test_no_api_v1_prefix_is_duplicated() -> None:
    duplicated = [path for path in _paths() if path.startswith("/api/v1/api/v1")]
    assert duplicated == []
