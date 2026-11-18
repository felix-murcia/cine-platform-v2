"""Tests unitarios para CheckAvailabilityUseCase (TDD: Red -> Green)."""
from unittest.mock import MagicMock

import pytest

from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient


class TestCheckAvailabilityUseCase:
    def test_execute_devuelve_available_y_unavailable(self):
        from src.download.application.use_cases.check_availability import (
            CheckAvailabilityUseCase,
        )
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.get_torrents.return_value = [
            Torrent(
                id=1, name="t1", hash_string="hash1", status="seeding",
                progress=1.0, rate_upload=100, rate_download=0,
            ),
            Torrent(
                id=2, name="t2", hash_string="hash2", status="downloading",
                progress=0.5, rate_upload=0, rate_download=50,
            ),
        ]
        uc = CheckAvailabilityUseCase(mock_client)
        result = uc.execute(hashes=["hash1", "hash2", "hash3"])

        assert result == {
            "available": ["hash1"],
            "unavailable": ["hash2", "hash3"],
        }

    def test_execute_lista_vacia_devuelve_listas_vacias(self):
        from src.download.application.use_cases.check_availability import (
            CheckAvailabilityUseCase,
        )
        mock_client = MagicMock(spec=ITorrentClient)
        mock_client.get_torrents.return_value = []
        uc = CheckAvailabilityUseCase(mock_client)
        result = uc.execute(hashes=["hash1"])

        assert result == {"available": [], "unavailable": ["hash1"]}

    def test_execute_hashes_vacios_devuelve_listas_vacias(self):
        from src.download.application.use_cases.check_availability import (
            CheckAvailabilityUseCase,
        )
        mock_client = MagicMock(spec=ITorrentClient)
        uc = CheckAvailabilityUseCase(mock_client)
        result = uc.execute(hashes=[])

        assert result == {"available": [], "unavailable": []}
        mock_client.get_torrents.assert_not_called()
