"""Tests para StopTorrentUseCase."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.ports.out import ITorrentClient


class TestStopTorrentUseCase:
    def test_execute_delegates(self):
        from src.download.application.use_cases.stop_torrent import StopTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.stop_torrent.return_value = True
        uc = StopTorrentUseCase(mock_client)
        assert uc.execute(7) is True
        mock_client.stop_torrent.assert_called_once_with(torrent_id=7)
