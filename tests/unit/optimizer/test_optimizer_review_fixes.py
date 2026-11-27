"""Hallazgos de la revisión de la Fase 4 sobre el optimizador."""

import threading
from copy import deepcopy
from unittest.mock import MagicMock, patch

import httpx
import pytest
from src.optimizer.adapters.outgoing import optimized_library as library
from src.optimizer.adapters.outgoing.ffmpeg_api_client import FFmpegAPIClient
from src.optimizer.application.services import monitor_optimization as module
from src.optimizer.domain.models import OptimizationJob
from tests.support.optimizer_service import build_service


class _Cola:
    def __init__(self, *jobs):
        self.jobs = {str(i): job for i, job in enumerate(jobs)}
        for key, job in self.jobs.items():
            job.id = key

    def get_status(self, job_id):
        return deepcopy(self.jobs.get(job_id))

    def update_job(self, job):
        self.jobs[str(job.id)] = deepcopy(job)
        return True

    def list_jobs(self, limit=None, offset=None):
        return [deepcopy(job) for job in self.jobs.values()]


@pytest.fixture(autouse=True)
def _sin_esperas(monkeypatch):
    monkeypatch.setattr(module.time, "sleep", lambda _s: None)


def _biblioteca(staging):
    return library.FilesystemOptimizedLibrary("/m", shared_outputs=str(staging))


def _en_marcha():
    return OptimizationJob(status="running", api_process_id="p1")


def _monitorizar(servicio, cliente):
    servicio._monitor._new_client = lambda: cliente
    servicio._monitor.run("0")


def _servicio(cola, api=None):
    return build_service(cola, api)


def test_el_cliente_distingue_proceso_desconocido_de_error_transitorio():
    client = FFmpegAPIClient(base_url="http://x", api_key="k")
    client._client = MagicMock()
    client._client.get.return_value = MagicMock(status_code=404)
    assert client.get_status("p") is None

    client._client.get.side_effect = httpx.ConnectError("caída")
    with pytest.raises(httpx.ConnectError):
        client.get_status("p")


def test_un_corte_breve_de_la_api_no_falla_el_trabajo():
    cola, cliente = _Cola(_en_marcha()), MagicMock()
    corte = [httpx.ConnectError("x")] * (module.MAX_CONSECUTIVE_API_FAILURES * 3)
    cliente.get_status.side_effect = [*corte, {"status": "cancelled"}]

    _monitorizar(_servicio(cola), cliente)

    assert cola.jobs["0"].status == "cancelled"


def test_un_corte_prolongado_falla_y_detiene_el_proceso():
    cola, cliente, api = _Cola(_en_marcha()), MagicMock(), MagicMock()
    cliente.get_status.side_effect = httpx.ConnectError("x")

    _monitorizar(_servicio(cola, api), cliente)

    assert cola.jobs["0"].status == "failed"
    assert cliente.get_status.call_count == module.MAX_CONSECUTIVE_TRANSIENT_ERRORS
    api.cancel_optimization.assert_called_once_with("p1")


def test_un_error_de_base_de_datos_no_mata_el_monitor():
    class _ColaQueFallaUnaVez(_Cola):
        fallos = 1

        def update_job(self, job):
            if self.fallos:
                self.fallos -= 1
                raise ConnectionError("BD reiniciando")
            return super().update_job(job)

    cola, cliente = _ColaQueFallaUnaVez(_en_marcha()), MagicMock()
    cliente.get_status.return_value = {"status": "cancelled"}

    _monitorizar(_servicio(cola), cliente)

    assert cola.jobs["0"].status == "cancelled"


def test_mover_a_la_biblioteca_no_bloquea_ni_admite_cancelar():
    cola, cliente = _Cola(_en_marcha()), MagicMock()
    cola.jobs["0"].output_path = "/biblioteca/x.mp4"
    cliente.get_status.return_value = {"status": "completed"}
    servicio = _servicio(cola)
    observado = {}

    def mover(_path):
        libre = servicio._guard.lock.acquire(blocking=False)
        if libre:
            servicio._guard.lock.release()
        observado["lock_libre"] = libre
        observado["cancelado"] = libre and servicio.cancel_optimization("0")
        return True

    servicio._monitor._library.publish = mover

    _monitorizar(servicio, cliente)

    assert observado == {"lock_libre": True, "cancelado": False}
    assert cola.jobs["0"].status == "completed"


def test_una_copia_interrumpida_no_deja_parcial_en_la_biblioteca(tmp_path):
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "x.mp4").write_bytes(b"video")
    destino = tmp_path / "lib" / "x.mp4"

    def copia_rota(_src, dst):
        with open(dst, "wb") as parcial:
            parcial.write(b"vi")
        raise OSError("disco lleno")

    with patch.object(library.shutil, "copyfile", side_effect=copia_rota):
        assert not _biblioteca(staging).publish(str(destino))

    assert list(destino.parent.iterdir()) == []
    assert (staging / "x.mp4").read_bytes() == b"video"


def test_cancelar_espera_a_que_termine_el_arranque():
    cola = _Cola(OptimizationJob())
    servicio = _servicio(cola)

    with servicio._guard.start_lock:
        hilo = threading.Thread(
            target=servicio.cancel_optimization, args=("0",), daemon=True
        )
        hilo.start()
        hilo.join(0.2)
        assert cola.jobs["0"].status == "queued"
    hilo.join(2)

    assert cola.jobs["0"].status == "cancelled"


def test_no_se_arranca_si_otro_trabajo_activo_usa_el_mismo_nombre(tmp_path):
    video = tmp_path / "v.mkv"
    video.write_bytes(b"x")
    otro = _en_marcha()
    otro.output_path = "/otra/categoria/Peli-optimized.mp4"
    nuevo = OptimizationJob(input_path=str(video), output_path="Peli")
    cola, api = _Cola(otro, nuevo), MagicMock()

    with patch.object(library, "sanitize_optimized_filename") as nombre:
        nombre.return_value = "Peli-optimized.mp4"
        _servicio(cola, api).start_optimization("1")

    assert cola.jobs["1"].status == "failed"
    api.start_optimization.assert_not_called()


def test_no_poder_borrar_el_staging_no_invalida_el_movimiento(tmp_path):
    staging = tmp_path / "staging"
    staging.mkdir()
    (staging / "x.mp4").write_bytes(b"video")
    destino = tmp_path / "lib" / "x.mp4"

    with patch.object(library.os, "remove", side_effect=OSError("solo lectura")):
        assert _biblioteca(staging).publish(str(destino))

    assert destino.read_bytes() == b"video"
