"""A-11: recuperación, cancelación y reintentos sin carreras."""

import threading
from copy import deepcopy
from unittest.mock import MagicMock, patch

import pytest

from adapters.outgoing.services import torrent_optimizer_service as module
from src.optimizer.domain.models import OptimizationJob


class _Cola:
    """Como la cola real: cada lectura devuelve una copia."""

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


def _servicio(cola, api=None):
    return module.TorrentOptimizerService(queue=cola, api=api or MagicMock())


def _monitorizar(servicio, cliente, job_id="0"):
    with patch.object(module, "FFmpegAPIClient", return_value=cliente) as fabrica:
        servicio._monitor_optimization(job_id)
    return fabrica


def test_el_monitor_no_resucita_un_trabajo_cancelado_durante_la_consulta():
    cola = _Cola(OptimizationJob(status="running", api_process_id="p1"))
    servicio = _servicio(cola)
    cliente = MagicMock()

    def estado(_pid):
        servicio.cancel_optimization("0")
        return {"status": "running", "progress": 50}

    cliente.get_status.side_effect = estado

    _monitorizar(servicio, cliente)

    assert cola.jobs["0"].status == "cancelled"


def test_el_monitor_usa_un_solo_cliente_y_lo_cierra():
    cola = _Cola(OptimizationJob(status="running", api_process_id="p1"))
    cliente = MagicMock()
    cliente.get_status.side_effect = [
        {"status": "running", "progress": 10},
        {"status": "running", "progress": 20},
        {"status": "error", "error": "fallo"},
    ]

    fabrica = _monitorizar(_servicio(cola), cliente)

    assert fabrica.call_count == 1
    cliente.close.assert_called_once_with()
    assert cola.jobs["0"].status == "failed"


def test_un_proceso_que_la_api_ya_no_conoce_acaba_en_fallo():
    cola = _Cola(OptimizationJob(status="running", api_process_id="p1"))
    cliente = MagicMock()
    cliente.get_status.return_value = None

    _monitorizar(_servicio(cola), cliente)

    assert cola.jobs["0"].status == "failed"
    assert cliente.get_status.call_count == module.MAX_CONSECUTIVE_API_FAILURES


def test_un_monitor_antiguo_se_retira_si_hay_otro_intento():
    cola = _Cola(OptimizationJob(status="running", api_process_id="viejo"))
    cliente = MagicMock()

    def estado(_pid):
        cola.jobs["0"].api_process_id = "nuevo"
        return {"status": "error", "error": "del proceso viejo"}

    cliente.get_status.side_effect = estado

    _monitorizar(_servicio(cola), cliente)

    assert cola.jobs["0"].status == "running"
    assert cliente.get_status.call_count == 1


def test_un_estado_intermedio_de_la_api_sigue_siendo_running():
    cola = _Cola(OptimizationJob(status="running", api_process_id="p1"))
    cliente = MagicMock()
    vistos = []

    def estado(_pid):
        vistos.append(cola.jobs["0"].status)
        if len(vistos) == 1:
            return {"status": "pending", "progress": 0}
        return {"status": "error"}

    cliente.get_status.side_effect = estado

    _monitorizar(_servicio(cola), cliente)

    assert vistos == ["running", "running"]


def test_cancelar_antes_de_tener_process_id_detiene_ffmpeg():
    job = OptimizationJob()
    job.start()
    cola, api = _Cola(job), MagicMock()
    intento = job.started_at

    def arrancar(*_args):
        cola.jobs["0"].status = "cancelled"
        return "p1"

    api.start_optimization.side_effect = arrancar

    _servicio(cola, api)._call_api_start("0", intento, "in", "out", [])

    api.cancel_optimization.assert_called_once_with("p1")
    assert cola.jobs["0"].status == "cancelled"
    assert cola.jobs["0"].api_process_id is None


def test_dos_arranques_simultaneos_lanzan_una_sola_codificacion(tmp_path):
    origen = tmp_path / "peli.mkv"
    origen.write_bytes(b"v")
    cola = _Cola(OptimizationJob(input_path=str(origen), output_path="x"))
    servicio = _servicio(cola)
    barrera = threading.Barrier(2)
    leer = cola.get_status

    def leer_a_la_vez(job_id):
        job = leer(job_id)
        try:
            barrera.wait(timeout=0.2)
        except threading.BrokenBarrierError:
            pass
        return job

    cola.get_status = leer_a_la_vez
    lanzados = []

    class _Hilo:
        def __init__(self, target, args=(), daemon=None):
            self.target = target

        def start(self):
            lanzados.append(self.target.__name__)

    reales = [threading.Thread(target=servicio.start_optimization, args=("0",)) for _ in "12"]
    with patch.object(module.threading, "Thread", _Hilo):
        for hilo in reales:
            hilo.start()
        for hilo in reales:
            hilo.join()

    assert lanzados.count("_call_api_start") == 1


def test_al_arrancar_se_reconecta_o_se_marca_fallido():
    cola = _Cola(
        OptimizationJob(status="running", api_process_id="p1"),
        OptimizationJob(status="started"),
        OptimizationJob(status="queued"),
        OptimizationJob(status="completed"),
    )

    with patch.object(module.threading, "Thread") as hilo:
        _servicio(cola).recover_interrupted()

    assert [job.status for job in cola.jobs.values()] == [
        "running",
        "failed",
        "queued",
        "completed",
    ]
    assert hilo.call_count == 1
    assert hilo.call_args.kwargs["args"] == ("0",)


def test_el_cliente_real_de_ffmpeg_se_puede_cerrar():
    cliente = module.FFmpegAPIClient(base_url="http://ffmpeg", api_key="k")

    cliente.close()

    assert cliente._client.is_closed
