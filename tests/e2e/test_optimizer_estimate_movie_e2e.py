"""M-07: movie_id se resuelve a la ruta de la película antes de estimar."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from adapters.incoming.api.v1.deps import get_uow
from server import app

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _estimar(movie):
    uow, encoder = MagicMock(), MagicMock()
    uow.movies.get_by_id.return_value = movie
    encoder.estimate_size.return_value = 10
    app.dependency_overrides[get_uow] = lambda: uow
    try:
        with patch(
            "adapters.incoming.api.v1.optimizer.encoder_service", return_value=encoder
        ):
            respuesta = TestClient(app).post(
                "/api/v1/optimizer/estimate", json={"movie_id": "m1"}
            )
    finally:
        app.dependency_overrides.pop(get_uow)
    return respuesta, encoder


def test_estima_con_la_ruta_de_la_pelicula():
    respuesta, encoder = _estimar(SimpleNamespace(path="/media/movies/p.mp4"))

    assert respuesta.status_code == 200
    encoder.estimate_size.assert_called_once_with("/media/movies/p.mp4", "balanced")


@pytest.mark.parametrize("movie", [None, SimpleNamespace(path="")])
def test_pelicula_sin_archivo_retorna_404(movie):
    respuesta, encoder = _estimar(movie)

    assert respuesta.status_code == 404
    encoder.estimate_size.assert_not_called()
