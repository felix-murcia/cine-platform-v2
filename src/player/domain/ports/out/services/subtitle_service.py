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

    def sync_subtitle(
        self,
        vtt_path: str,
        output_path: str,
        video_path: Optional[str] = None,
    ) -> Optional[str]:
        """Sincroniza un fichero WebVTT existente y lo guarda en output_path.

        Ajusta los timestamps del VTT para que coincidan con el audio del
        contenido (auto-sync). Si se provee video_path, detecta el silencio
        inicial del vídeo para calcular el desplazamiento necesario.
        Devuelve la ruta del fichero sincronizado, o None si no se puede
        sincronizar.
        """
        raise NotImplementedError
