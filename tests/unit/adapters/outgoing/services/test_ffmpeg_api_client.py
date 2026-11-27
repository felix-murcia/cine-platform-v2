"""Tests unitarios para FFmpegAPIClient: endpoint /optimize y timeout 600s (RED)."""
from unittest.mock import MagicMock, patch

import httpx

from src.optimizer.adapters.outgoing.ffmpeg_api_client import FFmpegAPIClient


class TestFFmpegApiClientEndpoint:
    def test_start_optimization_usa_endpoint_optimize(self):
        """La llamada POST debe ir a /optimize (legacy), no a /encode."""
        client = FFmpegAPIClient(
            base_url="http://ffmpeg-api:8080", api_key="test-key", timeout=600.0
        )
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"process_id": "proc-abc"}

        with patch.object(client._client, "post", return_value=mock_response) as m:
            result = client.start_optimization(
                "/shared/input/video.mkv",
                "/shared/output/video.optimized.mkv",
                ["-c:v", "h264_nvenc"],
            )
            assert result == "proc-abc"
            m.assert_called_once()
            args, kwargs = m.call_args
            assert args[0] == "/optimize"

    def test_timeout_es_600_segundos(self):
        """El httpx.Client debe construirse con timeout=600 (legacy usa 10 min)."""
        with patch("src.optimizer.adapters.outgoing.ffmpeg_api_client.httpx.Client") as m:
            FFmpegAPIClient(base_url="http://ffmpeg-api:8080", api_key="key")
            _, kw = m.call_args
            assert kw["timeout"] == 600.0

    def test_get_status_usa_api_process_id(self):
        """get_status consulta con el process_id de la API, no con el job_id."""
        client = FFmpegAPIClient(
            base_url="http://ffmpeg-api:8080", api_key="test-key", timeout=600.0
        )
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"status": "running", "progress": 50.0}

        with patch.object(client._client, "get", return_value=mock_response) as m:
            result = client.get_status("proc-abc")
            assert result == {"status": "running", "progress": 50.0}
            m.assert_called_once()
            args, _ = m.call_args
            assert args[0] == "/status/proc-abc"

    def test_cancel_optimization_usa_api_process_id(self):
        """cancel_optimization consulta con el process_id de la API."""
        client = FFmpegAPIClient(
            base_url="http://ffmpeg-api:8080", api_key="test-key", timeout=600.0
        )
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch.object(client._client, "post", return_value=mock_response) as m:
            result = client.cancel_optimization("proc-abc")
            assert result is True
            m.assert_called_once()
            args, _ = m.call_args
            assert args[0] == "/cancel/proc-abc"
