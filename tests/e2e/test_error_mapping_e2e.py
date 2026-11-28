"""A-19 y M-09: la entrada inválida y lo inexistente no acaban en 500."""

from unittest.mock import patch
from uuid import UUID

import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")

OPT = "/api/v1/optimizer"
NADA = "00000000-0000-0000-0000-0000000000ff"


@pytest.fixture(autouse=True)
def entorno():
    """Usuario con id UUID y Transmission sustituido."""
    usuario = UUID(NADA)
    with (
        patch(
            "src.watchlist.adapters.incoming.watchlist._usuario_id_session",
            return_value=usuario,
        ),
        patch("src.optimizer.adapters.incoming.optimizer.torrent_client"),
    ):
        yield


@pytest.mark.parametrize(
    ("metodo", "ruta", "cuerpo"),
    [
        ("get", f"/api/v1/player/progress/me/disco/{NADA}", None),
        ("get", f"/api/v1/watchlist/favorites/me/disco/{NADA}", None),
        ("delete", f"/api/v1/watchlist/favorites/me/disco/{NADA}", None),
        ("post", f"{OPT}/jobs", {"movie_id": "   "}),
        ("post", "/api/v1/catalog/movies", {"title": "   "}),
    ],
)
def test_entrada_invalida_es_error_del_cliente(client, metodo, ruta, cuerpo):
    kwargs = {"json": cuerpo} if cuerpo else {}

    response = getattr(client, metodo)(ruta, **kwargs)

    assert response.status_code in (400, 422), response.text


@pytest.mark.parametrize("accion", ["process/{}", "resume/{}", "jobs/{}/close"])
def test_trabajo_inexistente_es_404(client, accion):
    response = client.post(f"{OPT}/{accion.format(NADA)}")

    assert response.status_code == 404, response.text


def test_estado_desconocido_se_rechaza(client):
    job = client.post(f"{OPT}/jobs", json={"movie_id": "ede23ec7-21c4-526a-90ef-8728f681ec25"}).json()

    response = client.put(f"{OPT}/jobs/{job['id']}/status?status=volando")

    assert response.status_code == 422, response.text
    assert client.get(f"{OPT}/jobs/{job['id']}").json()["status"] == "queued"


def test_crear_trabajo_con_estado_desconocido_se_rechaza(client):
    response = client.post(f"{OPT}/jobs", json={"movie_id": "6ac46bcd-c75e-5446-9706-52a6c7155dc9", "status": "volando"})

    assert response.status_code == 422, response.text


@pytest.mark.parametrize("estado", ["started", "running", "completed", "cancelled"])
def test_process_no_relanza_un_trabajo_no_pendiente(client, estado):
    job = client.post(f"{OPT}/jobs", json={"movie_id": "6ac46bcd-c75e-5446-9706-52a6c7155dc9", "status": estado}).json()
    servicio = "src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service"

    with patch(servicio) as optimizador:
        response = client.post(f"{OPT}/process/{job['id']}")

    assert response.status_code == 400, response.text
    optimizador.return_value.start_optimization.assert_not_called()
