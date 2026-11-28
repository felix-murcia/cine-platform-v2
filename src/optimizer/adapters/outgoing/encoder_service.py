"""Adaptador de salida encoder - llamada HTTP a la API de FFmpeg"""

import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

from src.optimizer.domain.ports.out import IEncoderService


class EncoderService(IEncoderService):
    """Cliente HTTP del servicio de codificación FFmpeg (optimización de video)."""

    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0):
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._client = httpx.Client(base_url=self._base_url, timeout=timeout)

    def estimate_size(self, input_path: str, profile: str) -> int:
        try:
            resp = self._client.post(
                "/estimate",
                json={"input_path": input_path, "profile": profile},
                headers={"X-API-Key": self._api_key},
            )
            resp.raise_for_status()
            return int(resp.json().get("estimated_size", 0))
        except Exception:
            logger.exception("Encoder estimate failed")
            return 0

    def probe(self, file_path: str) -> dict:
        """Obtiene información técnica de un archivo vía API FFmpeg."""
        try:
            resp = self._client.post(
                "/probe",
                json={"file": file_path},
                headers={"X-API-Key": self._api_key},
            )
            if resp.status_code == 200:
                return resp.json()
            return {}
        except Exception:
            logger.exception("FFmpeg probe failed")
            return {}

    def get_video_info(self, file_path: str) -> dict:
        """Devuelve metadatos normalizados de un video."""
        data = self.probe(file_path)
        if not data:
            return {}

        fmt = data.get("format", {}) or {}
        streams = data.get("streams", []) or []
        video_streams = [s for s in streams if s.get("codec_type") == "video"]
        audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
        video = video_streams[0] if video_streams else {}
        audio = audio_streams[0] if audio_streams else {}

        width = _to_number(video.get("width"))
        height = _to_number(video.get("height"))

        return {
            "path": file_path,
            "filename": os.path.basename(file_path),
            "size": _to_number(fmt.get("size")),
            "duration": _to_number(fmt.get("duration")),
            "bit_rate": _to_number(fmt.get("bit_rate")),
            "vcodec": video.get("codec_name"),
            "width": width,
            "height": height,
            "resolution": _resolution(width, height),
            "fps": _frame_rate(
                video.get("r_frame_rate") or video.get("avg_frame_rate")
            ),
            "acodec": audio.get("codec_name"),
            "channels": _to_number(audio.get("channels")),
            "sample_rate": _to_number(audio.get("sample_rate")),
        }

    def check_health(self) -> bool:
        """Verifica que la API de FFmpeg está disponible."""
        try:
            resp = self._client.get(
                "/health",
                headers={"X-API-Key": self._api_key},
            )
            return resp.status_code == 200
        except Exception:
            logger.exception("FFmpeg health check failed")
            return False

    def gpu_available(self) -> dict:
        """Devuelve {success, gpu_available, gpu_name} del servicio de FFmpeg."""
        try:
            resp = self._client.get(
                "/gpu-status",
                headers={"X-API-Key": self._api_key},
            )
            if resp.status_code != 200:
                return {"success": False, "gpu_available": False, "gpu_name": None}
            data = resp.json() or {}
            return {
                "success": bool(data.get("success", True)),
                "gpu_available": bool(
                    data.get("gpu_available") or data.get("available")
                ),
                "gpu_name": data.get("gpu_name"),
            }
        except Exception:
            logger.exception("FFmpeg GPU check failed")
            return {"success": False, "gpu_available": False, "gpu_name": None}


def _to_number(value: Any) -> object | None:
    if value is None or value == "":
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return value
    return int(f) if f.is_integer() else f


def _frame_rate(rate: object | None) -> object | None:
    if rate is None or rate == "":
        return None
    parts = str(rate).split("/")
    try:
        num = float(parts[0])
        den = float(parts[1]) if len(parts) > 1 else 1.0
    except (TypeError, ValueError, IndexError):
        return None
    if den == 0:
        return None
    f = num / den
    return int(f) if f.is_integer() else f


def _resolution(width: object | None, height: object | None) -> str | None:
    if width is None or height is None:
        return None
    return f"{width}x{height}"
