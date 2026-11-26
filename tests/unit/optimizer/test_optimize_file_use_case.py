"""M-08: optimizar un archivo encola el trabajo y responde sin esperar."""

from unittest.mock import MagicMock

import pytest

from src.optimizer.application.use_cases.optimize_file import OptimizeFileUseCase
from src.optimizer.domain.ports.out import IOptimizationQueue
from src.shared.exceptions import ValidationException


def _cola():
    cola = MagicMock(spec=IOptimizationQueue)
    cola.enqueue.side_effect = lambda job: job
    cola.get_status.side_effect = lambda _id: cola.enqueue.call_args.args[0]
    return cola


def test_arranca_el_trabajo_en_segundo_plano_con_salida_en_la_biblioteca():
    cola, optimizador = _cola(), MagicMock()
    optimizador.start_optimization.side_effect = lambda _id: cola.enqueue.call_args.args[
        0
    ].start()

    result = OptimizeFileUseCase(cola, optimizador, is_file=lambda _p: True).execute(
        "/downloads/Peli (2000).mkv", "fast"
    )

    job = cola.enqueue.call_args.args[0]
    optimizador.start_optimization.assert_called_once_with(str(job.id))
    assert job.input_path == "/downloads/Peli (2000).mkv"
    assert job.filename == "Peli (2000).mkv"
    assert job.output_path is None
    assert result == {"id": str(job.id), "status": "started", "profile": "fast"}


def test_rechaza_un_archivo_que_no_existe():
    cola, optimizador = _cola(), MagicMock()
    caso = OptimizeFileUseCase(cola, optimizador, is_file=lambda _p: False)

    with pytest.raises(ValidationException):
        caso.execute("/downloads/nada.mkv")

    cola.enqueue.assert_not_called()
