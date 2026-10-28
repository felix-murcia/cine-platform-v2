"""Tests para ListTorrentsUseCase."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.models import Torrent


class TestListTorrentsUseCase:
    def test_execute_delegates(self):
        from src.download.application.use_cases.list_torrents import ListTorrentsUseCase
        mock_client = MagicMock()
        mock_client.get_torrents.return_value = [
            Torrent(id=1, name="t1", hash_string="h1", status=1, progress=0.5, size_when_done=100, downloaded_ever=50, upload_ratio=1.0, rate_upload=0, rate_download=100, eta=0, added_date=1000, done_date=2000, magnet_link="m1", files=[{"name": "f1", "size": 100}], category="c1", download_dir="/d1"),
        ]
        uc = ListTorrentsUseCase(mock_client)
        results = uc.execute(ids=[1])
        assert len(results) == 1
        mock_client.get_torrents.assert_called_once_with(ids=[1])

    def test_execute_no_ids(self):
        from src.download.application.use_cases.list_torrents import ListTorrentsUseCase
        mock_client = MagicMock()
        uc = ListTorrentsUseCase(mock_client)
        uc.execute()
        mock_client.get_torrents.assert_called_once_with(ids=None)
