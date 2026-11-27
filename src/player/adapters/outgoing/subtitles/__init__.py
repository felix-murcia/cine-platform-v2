"""Adaptadores de salida - Servicios de subtítulos (FFmpeg, OpenSubtitles, encadenado, alass)."""

from src.player.adapters.outgoing.subtitles.alass_subtitle_sync_adapter import (
    AlassSubtitleSyncAdapter,
)
from src.player.adapters.outgoing.subtitles.chained_subtitle_service import (
    ChainedSubtitleService,
)
from src.player.adapters.outgoing.subtitles.ffmpeg_subtitle_extractor import (
    FFmpegSubtitleExtractor,
)
from src.player.adapters.outgoing.subtitles.opensubtitles_adapter import (
    OpenSubtitlesAdapter,
)

__all__ = [
    "AlassSubtitleSyncAdapter",
    "ChainedSubtitleService",
    "FFmpegSubtitleExtractor",
    "OpenSubtitlesAdapter",
]
