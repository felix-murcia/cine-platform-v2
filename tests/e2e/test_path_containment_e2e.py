"""C-04 y A-22: las rutas, categorias e idiomas del cliente no salen de su base."""

from unittest.mock import MagicMock, patch

import pytest
import src.shared.config as config

pytestmark = pytest.mark.usefixtures("sesion_admin")

OPTIMIZE = "/api/v1/optimizer/optimize-torrent"


@pytest.fixture
def carpetas(tmp_path, monkeypatch):
    for nombre, variable in (
        ("movies", "MOVIES_FOLDER"),
        ("series", "SERIES_FOLDER"),
        ("downloads", "DOWNLOADS_FOLDER"),
    ):
        (tmp_path / nombre).mkdir()
        monkeypatch.setattr(config, variable, str(tmp_path / nombre))
    (tmp_path / "movies" / "accion").mkdir()
    return tmp_path


@pytest.mark.parametrize("category", ["..", "../fuera", "/etc", "accion/..", "nueva", "."])
def test_categoria_que_no_es_carpeta_existente_se_rechaza(client, carpetas, category):
    response = client.post(OPTIMIZE, json={"torrent_id": "1", "category": category})

    assert response.status_code == 422


@pytest.mark.parametrize("filename", ["..", "../x.mkv", "/etc/passwd", "a/b.mkv"])
def test_filename_con_ruta_se_rechaza(client, carpetas, filename):
    response = client.post(OPTIMIZE, json={"torrent_id": "1", "filename": filename})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "url,campo",
    [
        (OPTIMIZE, "input_path"),
        (f"{OPTIMIZE}/file", "file_path"),
        ("/api/v1/optimizer/estimate", "file_path"),
    ],
)
@pytest.mark.parametrize("ruta", ["/etc/passwd", "relativa.mkv", "{base}/movies/../x"])
def test_ruta_de_entrada_fuera_de_las_bases_se_rechaza(
    client, carpetas, url, campo, ruta
):
    body = {"torrent_id": "1", campo: ruta.format(base=carpetas)}

    assert client.post(url, json=body).status_code == 422


def test_ruta_dentro_de_las_bases_se_admite(client, carpetas):
    with patch(
        "adapters.incoming.api.v1.optimizer.EstimateOptimizationUseCase"
    ) as use_case:
        use_case.return_value.execute.return_value = MagicMock(to_dict=lambda: {})
        response = client.post(
            "/api/v1/optimizer/estimate",
            json={"file_path": f"{carpetas}/downloads/peli.mkv"},
        )

    assert response.status_code != 422


@pytest.mark.parametrize("lang", ["../../x", "es/..", "a" * 20, ""])
def test_idioma_no_valido_se_rechaza(client, lang):
    url = "/api/v1/stream/movie/1/subtitles"

    assert client.get(url, params={"lang": lang}).status_code == 422
    assert client.post(f"{url}/auto-sync", params={"lang": lang}).status_code == 422


def test_estimate_no_acepta_una_ruta_externa_como_movie_id(client):
    response = client.post("/api/v1/optimizer/estimate", json={"movie_id": "/etc/passwd"})

    assert response.status_code == 422
