"""C-01, C-02 y A-01: la cola persiste y cada trabajo existe una sola vez."""

from unittest.mock import patch

import pytest
from adapters.config.session import new_session
from adapters.outgoing.services.optimization_queue import OptimizationQueue
from src.optimizer.domain.models import OptimizationJob

pytestmark = pytest.mark.usefixtures("sesion_admin")

JOBS = "/api/v1/optimizer/jobs"


def _encolar(movie_id="peli"):
    job = OptimizationJob(movie_id=movie_id, status="queued", profile="balanced")
    return OptimizationQueue(new_session).enqueue(job)


def test_lo_encolado_se_lee_desde_otra_sesion(client):
    saved = _encolar()

    leido = OptimizationQueue(new_session).get_status(str(saved.id))

    assert leido is not None
    assert leido.movie_id == "peli"


def test_cancelar_y_borrar_persisten(client):
    job_id = str(_encolar().id)

    assert OptimizationQueue(new_session).cancel_job(job_id) is True
    assert OptimizationQueue(new_session).get_status(job_id).status == "cancelled"
    assert OptimizationQueue(new_session).delete(job_id) is True
    assert OptimizationQueue(new_session).get_status(job_id) is None
