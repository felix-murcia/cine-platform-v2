"""Composición del servicio de optimización para los tests."""

from unittest.mock import MagicMock

from adapters.outgoing.services.ffmpeg_params import build_encode_params
from adapters.outgoing.services.input_files import FilesystemInputFiles
from adapters.outgoing.services.optimized_library import FilesystemOptimizedLibrary
from adapters.outgoing.services.thread_runner import ThreadRunner
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)
from src.shared.config import DOWNLOAD_SEARCH_PATHS


def build_service(queue, api=None, **ports) -> TorrentOptimizerService:
    defaults = {
        "files": FilesystemInputFiles(DOWNLOAD_SEARCH_PATHS),
        "library": FilesystemOptimizedLibrary("/media/movies"),
        "encode_params": build_encode_params,
        "monitor_client": MagicMock,
        "runner": ThreadRunner(),
    }
    return TorrentOptimizerService(
        queue=queue, api=api or MagicMock(), **{**defaults, **ports}
    )
