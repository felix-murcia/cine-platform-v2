"""Tests unitarios para StartOptimizationTorrentUseCase (RED)."""
from uuid import uuid4
from unittest.mock import MagicMock

from src.optimizer.domain.ports.out import IOptimizationQueue


class TestStartOptimizationTorrentUseCase:
    def test_crea_trabajo_estado_quedado_con_perfil(self):
        from src.optimizer.application.use_cases.start_optimization_torrent import (
            StartOptimizationTorrentUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        saved = MagicMock(); saved.status = "queued"; saved.profile = "balanced"
        mock_queue.enqueue.return_value = saved

        uc = StartOptimizationTorrentUseCase(mock_queue)
        job = uc.execute(torrent_id="torrent-1", movie_id="3d4a9211-b6b7-5762-87fc-5426f3662be5", profile="balanced")

        assert job == saved
        mock_queue.enqueue.assert_called_once()
        arg = mock_queue.enqueue.call_args[0][0]
        assert arg.status == "queued"
        assert arg.profile == "balanced"

    def test_rechaza_sin_torrent_id_ni_movie_id(self):
        from src.optimizer.application.use_cases.start_optimization_torrent import (
            StartOptimizationTorrentUseCase,
        )
        uc = StartOptimizationTorrentUseCase(MagicMock(spec=IOptimizationQueue))
        try:
            uc.execute(torrent_id=None, movie_id=None)
        except ValueError:
            return
        raise AssertionError("Se esperaba ValueError")

    def test_acepta_solo_torrent_id_generando_job(self):
        from src.optimizer.application.use_cases.start_optimization_torrent import (
            StartOptimizationTorrentUseCase,
        )
        mock_queue = MagicMock(spec=IOptimizationQueue)
        saved = MagicMock(); saved.status = "queued"
        mock_queue.enqueue.return_value = saved
        uc = StartOptimizationTorrentUseCase(mock_queue)
        job = uc.execute(torrent_id="torrent-1", movie_id=None)
        assert job == saved
        arg = mock_queue.enqueue.call_args[0][0]
        assert arg.status == "queued"
        assert arg.profile == "balanced"
        # sin movie_id se genera uno a partir del torrent (uuid valido)
        import uuid as _uuid_mod
        _uuid_mod.UUID(str(arg.movie_id))
