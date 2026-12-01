"""Qué películas tienen sus subtítulos ya sincronizados (hallazgo 153)."""

from src.player.application.use_cases.auto_sync_subtitles import (
    synced_subtitle_path,
)
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.unit_of_work import MovieListing
from src.shared.kernel.files import IFileSystem


class ListSyncedSubtitlesUseCase:
    def __init__(
        self,
        movies: MovieListing,
        storage: IMediaStorage,
        cache_dir: str,
        files: IFileSystem,
    ):
        self._movies = movies
        self._storage = storage
        self._cache_dir = cache_dir
        self._files = files

    def execute(self, language: str = "es") -> list[str]:
        """Identificadores de las películas con su .vtt sincronizado."""
        return [
            str(movie.id)
            for movie in self._movies.list_all()
            if self._is_synced(movie.path, language)
        ]

    def _is_synced(self, path: str, language: str) -> bool:
        media_file = self._storage.resolve(path)
        return media_file is not None and self._files.exists(
            synced_subtitle_path(self._cache_dir, media_file.path, language)
        )
