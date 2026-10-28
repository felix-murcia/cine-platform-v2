"""Tests TDD para adaptador saliente EncoderService (FFmpeg)."""
from unittest.mock import Mock, patch

from adapters.outgoing.services.encoder_service import EncoderService


@patch("adapters.outgoing.services.encoder_service.httpx.Client")
class TestEncoderService:
    """EncoderService"""

    def test_encode_ok(self, mock_client_class):
        """encode 200 devuelve json del body"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.json.return_value = {"ok": True, "job_id": "j1"}
        mock_client.post.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.encode("/in.mp4", "/out.mp4", "h264")

        assert result == {"ok": True, "job_id": "j1"}
        args, kwargs = mock_client.post.call_args
        assert args[0] == "/encode"
        assert kwargs["json"]["input_path"] == "/in.mp4"
        assert kwargs["headers"]["X-API-Key"] == "key"

    def test_encode_error_devuelve_ok_falso(self, mock_client_class):
        """encode fallo devuelve ok False"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_client.post.side_effect = Exception("conexion caida")

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.encode("/in.mp4", "/out.mp4", "h264")

        assert result["ok"] is False

    def test_estimate_size(self, mock_client_class):
        """estimate_size devuelve tamaño estimado"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.json.return_value = {"estimated_size": 123456}
        mock_client.post.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.estimate_size("/in.mp4", "h264")

        assert result == 123456

    def test_probe_ok(self, mock_client_class):
        """probe 200 devuelve response.json()"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"streams": []}
        mock_client.post.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.probe("/video.mp4")

        assert result == {"streams": []}
        mock_client.post.assert_called_once_with(
            "/probe", json={"file": "/video.mp4"}, headers={"X-API-Key": "key"}
        )

    def test_probe_error_devuelve_vacio(self, mock_client_class):
        """probe fallo devuelve {}"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_client.post.side_effect = Exception("fallo")

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.probe("/video.mp4")

        assert result == {}

    def test_get_video_info_normalizado(self, mock_client_class):
        """get_video_info normaliza campos a partir de format y streams"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "format": {
                "filename": "/video.mp4",
                "size": "1000000",
                "duration": "120.5",
                "bit_rate": "5000000",
            },
            "streams": [
                {
                    "codec_type": "video",
                    "codec_name": "h264",
                    "width": 1920,
                    "height": 1080,
                    "r_frame_rate": "30/1",
                },
                {
                    "codec_type": "audio",
                    "codec_name": "aac",
                    "channels": 2,
                    "sample_rate": "48000",
                },
            ],
        }
        mock_client.post.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.get_video_info("/video.mp4")

        assert result["path"] == "/video.mp4"
        assert result["filename"] == "video.mp4"
        assert result["size"] == 1000000
        assert result["duration"] == 120.5
        assert result["bit_rate"] == 5000000
        assert result["vcodec"] == "h264"
        assert result["width"] == 1920
        assert result["height"] == 1080
        assert result["resolution"] == "1920x1080"
        assert result["fps"] == 30
        assert result["acodec"] == "aac"
        assert result["channels"] == 2
        assert result["sample_rate"] == 48000

    def test_get_video_info_vacio_devuelve_vacio(self, mock_client_class):
        """probe vacío devuelve {}"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.json.return_value = {}
        mock_client.post.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.get_video_info("/video.mp4")

        assert result == {}

    def test_check_health_true(self, mock_client_class):
        """health 200 devuelve True"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_client.get.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.check_health()

        assert result is True
        mock_client.get.assert_called_once_with("/health", headers={"X-API-Key": "key"})

    def test_check_health_false(self, mock_client_class):
        """health 500 devuelve False"""
        mock_client = Mock()
        mock_client_class.return_value = mock_client
        mock_resp = Mock()
        mock_resp.status_code = 500
        mock_client.get.return_value = mock_resp

        svc = EncoderService(base_url="http://localhost:5001/optimize", api_key="key")
        result = svc.check_health()

        assert result is False
