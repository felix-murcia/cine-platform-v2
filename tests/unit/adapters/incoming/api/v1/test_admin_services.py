"""Tests para el endpoint /api/v1/admin/services (TDD: Red -> Green)."""
from unittest.mock import AsyncMock, Mock, patch

import pytest

from adapters.incoming.api.v1.admin import admin_services


class TestAdminServices:
    """Tests para el endpoint de estado de servicios externos."""

    def _env_mock(self):
        return patch("os.environ.get", side_effect=lambda k, d=None: {
            "MOVIES_FOLDER": "/mnt/DATA_2TB/audiovisual",
            "FFMPEG_API_URL": "http://ffmpeg-api:8080",
        }.get(k, d))

    def _disk_mock(self):
        return patch("shutil.disk_usage", return_value=Mock(free=200_000_000_000, total=2_000_000_000_000))

    def _ffmpeg_mock(self, ok=True):
        mock_resp = Mock()
        mock_resp.ok = ok
        return patch("requests.get", return_value=mock_resp)

    @pytest.mark.asyncio
    async def test_services_all_ok(self):
        """Todos los servicios OK -> success=True, todos ok=True."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.return_value = None

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True

        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = [Mock(), Mock()]

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent), \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            result = await admin_services(session=mock_session, _admin=mock_admin)

        assert result["success"] is True
        assert result["services"]["transmission"]["ok"] is True
        assert result["services"]["prowlarr"]["ok"] is True
        assert result["services"]["jackett"]["ok"] is True
        assert result["services"]["database"]["ok"] is True
        assert result["services"]["disk"]["ok"] is True
        assert result["services"]["ffmpeg"]["ok"] is True

    @pytest.mark.asyncio
    async def test_services_transmission_down(self):
        """Transmission lanza excepcion -> ok=False."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.return_value = None

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True

        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", side_effect=Exception("RPC error")), \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            result = await admin_services(session=mock_session, _admin=mock_admin)

        assert result["services"]["transmission"]["ok"] is False
        assert "RPC error" in result["services"]["transmission"]["details"]

    @pytest.mark.asyncio
    async def test_services_prowlarr_down(self):
        """Prowlarr health() devuelve False -> ok=False."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.return_value = None

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = False

        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent), \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            result = await admin_services(session=mock_session, _admin=mock_admin)

        assert result["services"]["prowlarr"]["ok"] is False

    @pytest.mark.asyncio
    async def test_services_jackett_down(self):
        """Jackett health() devuelve False -> ok=False."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.return_value = None

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True

        mock_jackett = Mock()
        mock_jackett.health.return_value = False

        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent), \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            result = await admin_services(session=mock_session, _admin=mock_admin)

        assert result["services"]["jackett"]["ok"] is False

    @pytest.mark.asyncio
    async def test_services_database_down(self):
        """Database lanza excepcion -> ok=False."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.side_effect = Exception("DB connection refused")

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True

        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent), \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            result = await admin_services(session=mock_session, _admin=mock_admin)

        assert result["services"]["database"]["ok"] is False

    @pytest.mark.asyncio
    async def test_services_uses_di_container_not_broken_import(self):
        """Transmission usa contenedor DI, no el import roto de transmission.client."""
        mock_session = Mock()
        mock_admin = Mock()
        mock_session.execute.return_value = None

        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True

        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent) as mock_tc, \
             self._env_mock(), self._disk_mock(), self._ffmpeg_mock():
            await admin_services(session=mock_session, _admin=mock_admin)

        mock_tc.assert_called_once()
        mock_torrent.get_torrents.assert_called_once()
