"""Adaptador de salida cliente API FFmpeg - comunicación asíncrona con ffmpeg-api-prod."""

import logging
from typing import Any

import httpx

from src.optimizer.domain.ports.out import IOptimizerAPI
from src.optimizer.domain.ports.out.engine import ENGINE_START_TIMEOUT_SECONDS

logger = logging.getLogger(__name__)


class FFmpegAPIClient(IOptimizerAPI):
    """Cliente HTTP para comunicarse con la API de FFmpeg (ffmpeg-api-prod).

    Endpoints usados:
      - POST   /optimize   → inicia optimización, devuelve process_id (legacy)
      - GET    /status/{id} → consulta progreso de una optimización
      - POST   /cancel/{id} → cancela una optimización
      - GET    /gpu-status → verifica disponibilidad de GPU
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = ENGINE_START_TIMEOUT_SECONDS,
    ):
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout
        self._client = httpx.Client(base_url=self._base_url, timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def start_optimization(
        self, input_path: str, output_path: str, params: list[str]
    ) -> str:
        """Inicia una optimización en la API de FFmpeg.

        Devuelve el process_id asignado por la API.
        """
        try:
            resp = self._client.post(
                "/optimize",
                json={
                    "input": input_path,
                    "output": output_path,
                    "params": params,
                },
                headers={"X-API-Key": self._api_key},
            )
            resp.raise_for_status()
            data = resp.json()
            process_id = data.get("process_id") or data.get("id")
            if not process_id:
                raise RuntimeError(f"La API de FFmpeg no devolvió process_id: {data}")
            return str(process_id)
        except Exception as exc:
            logger.exception("FFmpegAPI start_optimization failed")
            raise RuntimeError(
                f"Error iniciando optimización en FFmpeg API: {exc}"
            ) from exc

    def get_status(self, process_id: str) -> dict[str, Any] | None:
        """Obtiene el estado de una optimización en la API de FFmpeg.

        Devuelve dict con keys como: status, progress, error, fps, bitrate, eta.
        O None si el proceso no existe. Los errores de red o del servidor se
        propagan: son transitorios y no significan que el proceso haya muerto.
        """
        resp = self._client.get(
            f"/status/{process_id}",
            headers={"X-API-Key": self._api_key},
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()

    def cancel_optimization(self, process_id: str) -> bool:
        """Cancela una optimización en la API de FFmpeg."""
        try:
            resp = self._client.post(
                f"/cancel/{process_id}",
                headers={"X-API-Key": self._api_key},
            )
            return resp.status_code == 200
        except Exception as exc:
            logger.warning(
                "FFmpegAPI cancel_optimization failed for %s: %s",
                process_id,
                exc,
                exc_info=True,
            )
            return False

    def check_gpu_available(self) -> dict:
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
            logger.exception("FFmpegAPI check_gpu_available failed")
            return {"success": False, "gpu_available": False, "gpu_name": None}
