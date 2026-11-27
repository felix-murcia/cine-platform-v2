"""
Adaptador de salida - Sincronización de subtítulos con alass-cli / ffsubsync.

Implementa el mismo flujo que legacy:
  1. alass-cli video_path input_srt output_srt  (alineación estructural)
  2. Fallback: ffs video_path -i input_srt -o output_vtt --no-fix-framerate
  3. Convertir SRT sincronizado a WebVTT con ffmpeg

Requiere alass-cli y ffsubsync instalados en el contenedor (mismo que legacy).
"""

import logging
import os
import subprocess

from src.player.domain.ports.out.services.subtitle_service import (
    ISubtitleSynchronizer,
)

logger = logging.getLogger(__name__)


class AlassSubtitleSyncAdapter(ISubtitleSynchronizer):
    """Sincroniza subtítulos usando alass-cli con fallback a ffsubsync."""

    # ------------------------------------------------------------------
    # Auto-sync de subtítulos (alass-cli / ffsubsync)
    # ------------------------------------------------------------------

    def sync_subtitle(
        self,
        subtitle_path: str,
        output_path: str,
        video_path: str | None = None,
    ) -> str | None:
        """Sincroniza un fichero de subtítulos (SRT o VTT) con el audio del
        video usando alass-cli (fallback ffsubsync).

        Flujo (equivalente a legacy):
          1. Si la entrada es VTT, convertir a SRT con ffmpeg.
          2. Ejecutar alass-cli video_path input_srt output_srt.
          3. Si alass falla, usar ffsubsync (ffs) como fallback.
          4. Convertir el SRT sincronizado a WebVTT con ffmpeg.
          5. Guardar en output_path.

        Devuelve output_path si tuvo éxito.
        Lanza una excepción si la sincronización falla (no hay silencios).
        """
        if not video_path:
            raise RuntimeError(
                "AlassSubtitleSyncAdapter: se requiere video_path para sincronizar"
            )

        if not os.path.exists(subtitle_path):
            raise RuntimeError(
                f"AlassSubtitleSyncAdapter: archivo de subtítulo no encontrado: {subtitle_path}"
            )

        if not os.path.exists(video_path):
            raise RuntimeError(
                f"AlassSubtitleSyncAdapter: archivo de video no encontrado: {video_path}"
            )

        # Paso 1: asegurar entrada SRT (alass-cli trabaja con SRT)
        srt_input = subtitle_path
        if subtitle_path.lower().endswith(".vtt"):
            srt_input = output_path + ".tmp.srt"
            self._vtt_to_srt(subtitle_path, srt_input)

        # Paso 2: alinear con alass-cli (fallback ffsubsync)
        srt_output = output_path + ".tmp.sync.srt"
        self._align_with_alass(video_path, srt_input, srt_output)

        # Paso 3: convertir SRT sincronizado a WebVTT
        self._srt_to_vtt(srt_output, output_path)

        # Limpiar temporales
        self._cleanup(srt_input if srt_input != subtitle_path else None, srt_output)

        logger.info("Subtítulo sincronizado con alass/ffsubsync: %s", output_path)
        return output_path

    # ------------------------------------------------------------------
    # Operaciones internas
    # ------------------------------------------------------------------

    @staticmethod
    def _vtt_to_srt(vtt_path: str, srt_path: str) -> None:
        """Convierte VTT a SRT usando ffmpeg. Lanza excepción si falla."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", vtt_path, srt_path],
                capture_output=True,
                timeout=60,
                check=False,
            )
            if result.returncode != 0 or not os.path.exists(srt_path):
                raise RuntimeError(
                    f"ffmpeg VTT->SRT falló (rc={result.returncode}): "
                    f"{result.stderr.decode(errors='replace')[:300]}"
                )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"ffmpeg no disponible o timeout: {e}") from e

    @staticmethod
    def _srt_to_vtt(srt_path: str, vtt_path: str) -> None:
        """Convierte SRT a WebVTT usando ffmpeg. Lanza excepción si falla."""
        try:
            result = subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", srt_path, vtt_path],
                capture_output=True,
                timeout=60,
                check=False,
            )
            if result.returncode != 0 or not os.path.exists(vtt_path):
                raise RuntimeError(
                    f"ffmpeg SRT->VTT falló (rc={result.returncode}): "
                    f"{result.stderr.decode(errors='replace')[:300]}"
                )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            raise RuntimeError(f"ffmpeg no disponible o timeout: {e}") from e

    def _align_with_alass(
        self, video_path: str, srt_input: str, srt_output: str
    ) -> None:
        """Ejecuta alass-cli para alinear subtítulos con el audio.

        Si alass-cli falla o no está disponible, usa ffsubsync (ffs) como
        fallback. Lanza excepción si ambos fallan.
        """
        errores = []

        # Intento 1: alass-cli
        try:
            result = subprocess.run(
                ["alass-cli", video_path, srt_input, srt_output],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )
            if result.returncode == 0 and os.path.exists(srt_output):
                logger.info("alass-cli alineación exitosa")
                return
            errores.append(
                f"alass-cli (rc={result.returncode}): "
                f"{result.stderr[:300] if result.stderr else ''}"
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            errores.append(f"alass-cli no disponible o timeout: {e}")

        # Intento 2: ffsubsync (ffs) como fallback
        try:
            result = subprocess.run(
                [
                    "ffs",
                    video_path,
                    "-i",
                    srt_input,
                    "-o",
                    srt_output,
                    "--no-fix-framerate",
                ],
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )
            if result.returncode == 0 and os.path.exists(srt_output):
                logger.info("ffsubsync alineación exitosa (fallback)")
                return
            errores.append(
                f"ffsubsync (rc={result.returncode}): "
                f"{result.stderr[:300] if result.stderr else ''}"
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            errores.append(f"ffsubsync no disponible o timeout: {e}")

        raise RuntimeError(
            "alass-cli y ffsubsync fallaron al sincronizar subtítulos: "
            + "; ".join(errores)
        )

    @staticmethod
    def _cleanup(*paths: str | None) -> None:
        """Elimina archivos temporales si existen."""
        for path in paths:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError as e:
                    logger.debug("No se pudo borrar el temporal %s: %s", path, e)
