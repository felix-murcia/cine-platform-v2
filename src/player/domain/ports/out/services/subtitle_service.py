"""Puerto de salida - Detección y extracción de subtítulos de un archivo de vídeo.

Este dominio es agnóstico a cualquier infraestructura (ffmpeg, OpenSubtitles,
sistema de archivos). Define el contrato que los adaptadores de salida deben
implementar para ofrecer subtítulos reales (no inventados) al reproductor.
"""
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class SubtitleTrack:
    """Representa una pista de subtítulos detectada en un archivo de vídeo."""

    index: int      # índice de pista dentro del archivo
    language: str   # código ISO 639 (e.g. 'spa', 'eng', 'und')
    title: str      # etiqueta legible (e.g. 'Español', '')
    codec: str      # 'subrip', 'ass', 'webvtt', 'mov_text', etc.


class ISubtitleService:
    """Puerto de salida para detección y extracción de subtítulos embebidos."""

    def list_tracks(self, file_path: str) -> List[SubtitleTrack]:
        """Devuelve las pistas de subtítulos de texto que contiene el archivo."""
        raise NotImplementedError

    def extract_to_vtt(
        self,
        file_path: str,
        track_index: int,
        output_path: str,
    ) -> bool:
        """Extrae la pista indicada y la guarda como WebVTT en output_path.

        Devuelve True si la extracción fue correcta.
        """
        raise NotImplementedError

    def get_or_extract(
        self,
        file_path: str,
        language: Optional[str],
        cache_dir: str,
        imdb_id: Optional[str] = None,
        title: Optional[str] = None,
        year: Optional[int] = None,
    ) -> Optional[str]:
        """Devuelve la ruta de un .vtt listo para servir.

        Busca en caché primero; si no existe, extrae (o descarga).
        language=None selecciona la primera pista disponible.
        Devuelve None si el archivo no tiene pistas de texto extraíbles.

        Args:
            imdb_id: ID de IMDb de la película/episodio (para búsqueda precisa en OpenSubtitles).
            title: Título de la obra (fallback si no hay IMDB ID).
            year: Año de la obra (fallback si no hay IMDB ID).
        """
        raise NotImplementedError

    def download_raw_subtitle(
        self,
        file_path: str,
        lang_code: str,
        output_path: str,
        imdb_id: Optional[str] = None,
    ) -> bool:
        """Descarga el subtítulo raw (usualmente SRT) desde OpenSubtitles y lo
        guarda en output_path sin convertir.

        Devuelve True si se descargó correctamente.
        Lanza una excepción si la descarga falla (no hay silencios).

        Args:
            imdb_id: ID de IMDb (búsqueda unívoca en OpenSubtitles).
        """
        raise NotImplementedError

    def sync_subtitle(
        self,
        subtitle_path: str,
        output_path: str,
        video_path: Optional[str] = None,
    ) -> str:
        """Sincroniza un fichero de subtítulos (SRT o VTT) con el audio del
        video usando alass-cli (fallback ffsubsync).

        Devuelve la ruta del fichero sincronizado.
        Lanza una excepción si la sincronización falla (no hay silencios).
        """
        raise NotImplementedError
