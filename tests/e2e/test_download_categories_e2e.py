"""Tests E2E para GET /api/v1/downloads/categories."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def categories_client():
    """TestClient con MOVIES_FOLDER mockeado."""
    _DIRS = {"action", "comedy", "drama"}

    def _isdir(path):
        return any(path.endswith("/" + d) for d in _DIRS) or path == "/mnt/test/movies"

    with patch("src.download.adapters.outgoing.category_folders.os.path.isdir", side_effect=_isdir), \
         patch("src.download.adapters.outgoing.category_folders.os.listdir", return_value=["action", "comedy", "drama", "readme.txt"]), \
         patch("src.download.adapters.outgoing.category_folders.os.path.join", side_effect=lambda *args: "/".join(args)), \
         patch("src.download.adapters.incoming.download.MOVIES_FOLDER", "/mnt/test/movies"):

        from server import app
        yield TestClient(app)


def test_get_download_categories_lista_solo_directorios(categories_client):
    client = categories_client
    resp = client.get("/api/v1/downloads/categories")
    assert resp.status_code == 200
    data = resp.json()
    # readme.txt no es directorio, no debería aparecer
    names = [c["name"] for c in data]
    assert "action" in names
    assert "comedy" in names
    assert "drama" in names
    assert "readme.txt" not in names


def test_get_download_categories_dir_inexistente_retorna_vacio(categories_client):
    client = categories_client
    with patch("src.download.adapters.outgoing.category_folders.os.path.isdir", return_value=False):
        resp = client.get("/api/v1/downloads/categories")
        assert resp.status_code == 200
        assert resp.json() == []
