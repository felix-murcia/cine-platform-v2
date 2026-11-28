"""C-12: una única fila de progreso por usuario y medio."""

import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")

URL = "/api/v1/player/progress"


def _guardar(client, **campos):
    cuerpo = {"media_type": "movie", "media_id": "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c", "duration": 100} | campos
    return client.post(URL, json=cuerpo)


def test_guardar_dos_veces_actualiza_la_misma_fila(client):
    primero = _guardar(client, position=10, watch_count=1)
    segundo = _guardar(client, position=20, watch_count=1)

    assert segundo.status_code == 201, segundo.text
    assert segundo.json()["id"] == primero.json()["id"]
    filas = client.get(f"{URL}/me").json()
    assert [(f["position"], f["watch_count"]) for f in filas] == [(20, 1)]


@pytest.mark.parametrize(
    "campos, completado",
    [
        ({"position": 50}, False),
        ({"position": 95}, True),
        ({"position": 50, "is_completed": True}, True),
    ],
)
def test_completado_por_posicion_o_por_el_cliente(client, campos, completado):
    assert _guardar(client, **campos).json()["is_completed"] is completado


def test_posicion_mayor_que_la_duracion_se_rechaza(client):
    assert _guardar(client, position=101).status_code == 422
