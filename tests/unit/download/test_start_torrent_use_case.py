"""Tests para StartTorrentUseCase."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.ports.out import ITorrentClient


class TestStartTorrentUseCase:
    def test_execute_delegates(self):
        from src.download.application.use_cases.start_torrent import StartTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.start_torrent.return_value = True
        uc = StartTorrentUseCase(mock_client)
        assert uc.execute(9) is True
        mock_client.start_torrent.assert_called_once_with(torrent_id=9)
