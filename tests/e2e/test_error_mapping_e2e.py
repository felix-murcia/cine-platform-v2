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
    v1 = "adapters.incoming.api.v1"
    with (
        patch(f"{v1}.player._usuario_id_session", return_value=usuario),
        patch(f"{v1}.watchlist._usuario_id_session", return_value=usuario),
        patch(f"{v1}.optimizer.torrent_client"),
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
