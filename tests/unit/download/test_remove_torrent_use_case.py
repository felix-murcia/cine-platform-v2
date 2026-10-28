"""Tests para RemoveTorrentUseCase."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.ports.out import ITorrentClient


class TestRemoveTorrentUseCase:
    def test_execute_delegates(self):
        from src.download.application.use_cases.remove_torrent import RemoveTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.remove_torrent.return_value = True
        uc = RemoveTorrentUseCase(mock_client)
        assert uc.execute(42) is True
        mock_client.remove_torrent.assert_called_once_with(torrent_id=42, delete_files=False)

    def test_execute_with_delete_files(self):
        from src.download.application.use_cases.remove_torrent import RemoveTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.remove_torrent.return_value = True
        uc = RemoveTorrentUseCase(mock_client)
        assert uc.execute(42, delete_files=True) is True
        mock_client.remove_torrent.assert_called_once_with(torrent_id=42, delete_files=True)
