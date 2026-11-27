"""Las búsquedas de trabajos en curso no recorren todo el historial."""

from unittest.mock import MagicMock

from src.optimizer.adapters.outgoing.optimization_queue import OptimizationQueue
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)


def test_recuperar_interrumpidos_solo_consulta_los_activos():
    queue = MagicMock()
    queue.list_active.return_value = []
    service = TorrentOptimizerService(queue, *[MagicMock() for _ in range(6)])

    service.recover_interrupted()

    queue.list_active.assert_called_once_with()
    queue.list_jobs.assert_not_called()


def test_la_cola_pide_al_repositorio_todos_los_activos():
    session = MagicMock()
    query = session.query.return_value.filter.return_value.order_by.return_value
    query.limit.return_value.all.return_value = []

    assert OptimizationQueue(lambda: session).list_active() == []
    query.limit.assert_called_once_with(None)
