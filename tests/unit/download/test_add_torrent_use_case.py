"""Tests para AddTorrentUseCase."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.ports.out import ITorrentClient


class TestAddTorrentUseCase:
    def test_execute_delegates(self):
        from src.download.application.use_cases.add_torrent import AddTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.add_torrent.return_value = {"id": 1, "name": "t", "hash": "h", "category": "c", "download_dir": "d"}
        uc = AddTorrentUseCase(mock_client)
        result = uc.execute("magnet:?xt=abc", category="c", download_dir="/d", paused=True)
        assert result["id"] == 1
        mock_client.add_torrent.assert_called_once_with(source="magnet:?xt=abc", category="c", download_dir="/d", paused=True)

    def test_execute_empty_source_raises(self):
        from src.download.application.use_cases.add_torrent import AddTorrentUseCase
        mock_client = MagicMock(spec=ITorrentClient)
        uc = AddTorrentUseCase(mock_client)
        with pytest.raises(ValueError):
            uc.execute("")
        mock_client.add_torrent.assert_not_called()
