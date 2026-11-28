"""Reglas que aplican los routers de comments, player y optimizer (hallazgo 27)."""

from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

import pytest
from server import app
from src.bootstrap import session as session_module
from src.comments.adapters.persistence.comment_model import CommentModel
from src.optimizer.domain.models import OptimizationJob
from src.shared.adapters.incoming import auth_deps
from src.user.domain.models import User, UserRole

_OPTIMIZER = "src.optimizer.adapters.incoming.optimizer"
_JOB_ID = "11111111-1111-1111-1111-111111111111"


def _como(client, user_id, role=UserRole.USER):
    user = User(
        id=user_id,
        email="u@test.c",
        username="u",
        role=role,
        roles=[],
        is_active=True,
    )
    app.dependency_overrides[auth_deps.get_current_user] = lambda: user
    app.dependency_overrides[auth_deps.require_csrf] = lambda: None
    app.dependency_overrides[auth_deps.require_admin] = lambda: user
    return client


@pytest.fixture
def sesion(client):
    yield lambda *args: _como(client, *args)
    app.dependency_overrides.clear()


def _comentario(autor):
    comment_id = str(uuid4())
    with session_module._Session() as session:
        session.add(
            CommentModel(
                id=comment_id,
                user_id=autor,
                username="u",
                movie_id=str(uuid4()),
                movie_title="Alfa",
                comment_text="hola",
                created_at=datetime(2026, 1, 1),
                updated_at=datetime(2026, 1, 1),
            )
        )
        session.commit()
    return comment_id


def test_solo_el_autor_o_un_admin_modifica_un_comentario(sesion):
    autor, otro = str(uuid4()), str(uuid4())
    url = f"/api/v1/comments/{_comentario(autor)}"
    cuerpo = {"comment_text": "editado", "movie_id": str(uuid4())}
    ausente = f"/api/v1/comments/{uuid4()}"

    ajeno = sesion(otro)
    for respuesta in (ajeno.put(url, json=cuerpo), ajeno.delete(url)):
        assert respuesta.status_code == 403
        assert respuesta.json()["detail"] == "No eres el autor de este comentario"
    assert ajeno.put(ausente, json=cuerpo).status_code == 404
    assert ajeno.delete(ausente).status_code == 404

    assert sesion(autor).put(url, json=cuerpo).json()["comment_text"] == "editado"
    assert sesion(otro, UserRole.ADMIN).delete(url).status_code == 204


def test_marcar_completado(sesion):
    client = sesion(str(uuid4()))
    media_id = str(uuid4())
    url = f"/api/v1/player/progress/me/movie/{media_id}/complete"

    ausente = client.post(url)
    assert (ausente.status_code, ausente.json()["detail"]) == (
        404,
        "Progress not found",
    )

    client.post(
        "/api/v1/player/progress",
        json={
            "media_type": "movie",
            "media_id": media_id,
            "position": 1,
            "duration": 10,
        },
    )
    assert client.post(url).json()["is_completed"] is True


def test_reintentar(sesion):
    client = sesion(str(uuid4()))
    url = "/api/v1/optimizer/retry/b04bbece-9dbc-5c40-ac1e-106d28ec2d05"
    job = OptimizationJob(id="b04bbece-9dbc-5c40-ac1e-106d28ec2d05", movie_id="ca996425-384f-58b0-8c25-be950041619d", status="queued")
    with (
        patch(f"{_OPTIMIZER}.optimization_queue") as queue,
        patch(f"{_OPTIMIZER}.torrent_optimizer_service") as service,
    ):
        queue.return_value.get_status.return_value = None
        assert client.post(url).status_code == 404

        queue.return_value.get_status.return_value = job
        assert client.post(url).json() == {
            "id": "b04bbece-9dbc-5c40-ac1e-106d28ec2d05",
            "status": "queued",
            "message": "Reintento de optimización iniciado.",
        }
        service.return_value.start_optimization.assert_called_once_with("b04bbece-9dbc-5c40-ac1e-106d28ec2d05")

        job.status = "running"
        assert client.post(url).json() == {
            "status": "running",
            "message": "El trabajo no está en estado reintenable",
        }
        service.return_value.start_optimization.assert_called_once()


def test_el_trabajo_queda_encolado_si_no_puede_arrancar(sesion):
    client = sesion(str(uuid4()))
    job = OptimizationJob(id=_JOB_ID, movie_id="ca996425-384f-58b0-8c25-be950041619d", status="queued")
    with (
        patch(f"{_OPTIMIZER}.optimization_queue") as queue,
        patch(f"{_OPTIMIZER}.torrent_optimizer_service", side_effect=RuntimeError),
    ):
        queue.return_value.enqueue.return_value = job
        respuesta = client.post(
            "/api/v1/optimizer/optimize-torrent", json={"movie_id": "ca996425-384f-58b0-8c25-be950041619d"}
        )

    assert (respuesta.status_code, respuesta.json()["status"]) == (200, "queued")


def test_editar_un_comentario_solo_exige_los_campos_que_cambian(sesion):
    autor = str(uuid4())
    url = f"/api/v1/comments/{_comentario(autor)}"
    client = sesion(autor)

    editado = client.put(url, json={"comment_text": "nuevo", "is_spoiler": True})
    vacio = client.put(url, json={"comment_text": ""})

    assert editado.status_code == 200, editado.text
    assert (editado.json()["comment_text"], editado.json()["is_spoiler"]) == (
        "nuevo",
        True,
    )
    assert vacio.status_code == 422
