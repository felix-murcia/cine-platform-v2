"""Tests para el endpoint /api/v1/admin/downloads/health (TDD: Red -> Green)."""
from unittest.mock import AsyncMock, Mock, patch

import pytest
from fastapi import HTTPException

from adapters.incoming.api.v1.admin import admin_downloads_health


class TestAdminDownloadsHealth:
    """Tests para el endpoint de health del stack de adquisición."""

    @pytest.mark.asyncio
    async def test_health_all_ok(self):
        """Todos los servicios OK -> success=True."""
        mock_session = Mock()
        mock_admin = Mock()
        
        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True
        
        mock_jackett = Mock()
        mock_jackett.health.return_value = True
        
        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = [Mock(), Mock()]  # 2 torrents

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent):
            result = await admin_downloads_health(session=mock_session, _admin=mock_admin)

        assert result["success"] is True
        assert result["services"]["prowlarr"]["ok"] is True
        assert result["services"]["jackett"]["ok"] is True
        assert result["services"]["transmission"]["ok"] is True
        assert "2 torrents" in result["services"]["transmission"]["details"]

    @pytest.mark.asyncio
    async def test_health_prowlarr_down(self):
        """Prowlarr caído -> success=False."""
        mock_session = Mock()
        mock_admin = Mock()
        
        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = False
        
        mock_jackett = Mock()
        mock_jackett.health.return_value = True
        
        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent):
            result = await admin_downloads_health(session=mock_session, _admin=mock_admin)

        assert result["success"] is False
        assert result["services"]["prowlarr"]["ok"] is False
        assert result["services"]["jackett"]["ok"] is True
        assert result["services"]["transmission"]["ok"] is True

    @pytest.mark.asyncio
    async def test_health_jackett_exception(self):
        """Jackett lanza excepción -> ok=False con detalles."""
        mock_session = Mock()
        mock_admin = Mock()
        
        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True
        
        mock_torrent = Mock()
        mock_torrent.get_torrents.return_value = []

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", side_effect=Exception("Connection refused")), \
             patch("adapters.incoming.api.v1.deps.torrent_client", return_value=mock_torrent):
            result = await admin_downloads_health(session=mock_session, _admin=mock_admin)

        assert result["success"] is False
        assert result["services"]["prowlarr"]["ok"] is True
        assert result["services"]["jackett"]["ok"] is False
        assert "Connection refused" in result["services"]["jackett"]["details"]

    @pytest.mark.asyncio
    async def test_health_transmission_exception(self):
        """Transmission lanza excepción -> ok=False con detalles."""
        mock_session = Mock()
        mock_admin = Mock()
        
        mock_prowlarr = Mock()
        mock_prowlarr.health.return_value = True
        
        mock_jackett = Mock()
        mock_jackett.health.return_value = True

        with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr), \
             patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett), \
             patch("adapters.incoming.api.v1.deps.torrent_client", side_effect=Exception("RPC error")):
            result = await admin_downloads_health(session=mock_session, _admin=mock_admin)

        assert result["success"] is False
        assert result["services"]["prowlarr"]["ok"] is True
        assert result["services"]["jackett"]["ok"] is True
        assert result["services"]["transmission"]["ok"] is False
        assert "RPC error" in result["services"]["transmission"]["details"]