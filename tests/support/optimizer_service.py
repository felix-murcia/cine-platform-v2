"""Composición del servicio de optimización para los tests."""

from unittest.mock import MagicMock

from src.optimizer.adapters.outgoing.ffmpeg_params import build_encode_params
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.adapters.outgoing.optimized_library import FilesystemOptimizedLibrary
from src.optimizer.adapters.outgoing.thread_runner import ThreadRunner
from src.optimizer.application.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)
from src.shared.config import DOWNLOAD_SEARCH_PATHS


def build_service(queue, api=None, **ports) -> TorrentOptimizerService:
    defaults = {
        "files": FilesystemInputFiles(DOWNLOAD_SEARCH_PATHS, allowed_bases=["/"]),
        "library": FilesystemOptimizedLibrary("/media/movies"),
        "encode_params": build_encode_params,
        "monitor_client": MagicMock,
        "runner": ThreadRunner(),
    }
    return TorrentOptimizerService(
        queue=queue, api=api or MagicMock(), **{**defaults, **ports}
    )
