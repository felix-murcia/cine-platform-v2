"""C-01, C-02 y A-01: la cola persiste y cada trabajo existe una sola vez."""

from unittest.mock import patch

import pytest
from src.bootstrap.session import new_session
from src.optimizer.adapters.outgoing.optimization_queue import OptimizationQueue
from src.optimizer.domain.models import OptimizationJob

pytestmark = pytest.mark.usefixtures("sesion_admin")

JOBS = "/api/v1/optimizer/jobs"


def _encolar(movie_id="ede23ec7-21c4-526a-90ef-8728f681ec25"):
    job = OptimizationJob(movie_id=movie_id, status="queued", profile="balanced")
    return OptimizationQueue(new_session).enqueue(job)


def test_lo_encolado_se_lee_desde_otra_sesion(client):
    saved = _encolar()

    leido = OptimizationQueue(new_session).get_status(str(saved.id))

    assert leido is not None
    assert str(leido.movie_id) == "ede23ec7-21c4-526a-90ef-8728f681ec25"


def test_actualizar_y_borrar_persisten(client):
    job = _encolar()
    job_id = str(job.id)
    job.update_status("cancelled")

    assert OptimizationQueue(new_session).update_job(job) is True
    assert OptimizationQueue(new_session).get_status(job_id).status == "cancelled"
    assert OptimizationQueue(new_session).delete(job_id) is True
    assert OptimizationQueue(new_session).get_status(job_id) is None


def test_crear_trabajo_persiste_una_sola_fila_con_el_id_devuelto(client):
    creado = client.post(
        JOBS, json={"movie_id": "ede23ec7-21c4-526a-90ef-8728f681ec25", "status": "queued", "profile": "balanced"}
    )

    assert creado.status_code == 201
    assert [j["id"] for j in client.get(JOBS).json()] == [creado.json()["id"]]


def test_procesar_inicia_el_servicio_de_optimizacion(client):
    job_id = str(_encolar().id)

    with patch(
        "src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service"
    ) as servicio:
        response = client.post(f"/api/v1/optimizer/process/{job_id}")

    assert response.status_code == 200
    servicio.return_value.start_optimization.assert_called_once_with(job_id)
