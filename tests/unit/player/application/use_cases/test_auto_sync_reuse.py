"""El auto-sync reutiliza lo ya sincronizado y no repite trabajos simultáneos."""

import os
import threading
import time

from src.player.application.use_cases.auto_sync_subtitles import AutoSyncSubtitlesUseCase
from src.shared.adapters.local_file_system import LocalFileSystem


class _Entity:
    path = "movies/dune.mkv"
    imdb_id = "tt123"


class _Movies:
    def get_by_id(self, movie_id):
        return _Entity()


class _Uow:
    movies = _Movies()


class _Storage:
    def resolve(self, path):
        return type("MediaFile", (), {"path": "/media/movies/dune.mkv"})()


class _Downloader:
    def __init__(self):
        self.calls = 0

    def download_raw_subtitle(self, file_path, lang_code, output_path, imdb_id=None):
        self.calls += 1
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("raw")
        return True


class _Synchronizer:
    def __init__(self, delay=0.0):
        self.calls = 0
        self._delay = delay

    def sync_subtitle(self, subtitle_path, output_path, video_path=None):
        self.calls += 1
        time.sleep(self._delay)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT")
        return output_path


def _use_case(cache_dir, downloader, synchronizer):
    return AutoSyncSubtitlesUseCase(
        _Uow(), _Storage(), downloader, synchronizer,
        cache_dir=str(cache_dir), files=LocalFileSystem(),
    )


def test_reutiliza_el_subtitulo_ya_sincronizado(tmp_path):
    downloader, synchronizer = _Downloader(), _Synchronizer()
    use_case = _use_case(tmp_path, downloader, synchronizer)

    first = use_case.execute("movie", "m-1", "es")
    second = use_case.execute("movie", "m-1", "es")

    assert first == second
    assert (downloader.calls, synchronizer.calls) == (1, 1)


def test_force_vuelve_a_sincronizar(tmp_path):
    downloader, synchronizer = _Downloader(), _Synchronizer()
    use_case = _use_case(tmp_path, downloader, synchronizer)

    use_case.execute("movie", "m-1", "es")
    use_case.execute("movie", "m-1", "es", force=True)

    assert synchronizer.calls == 2


def test_un_subtitulo_sin_sincronizar_no_cuenta_como_sincronizado(tmp_path):
    downloader, synchronizer = _Downloader(), _Synchronizer()
    use_case = _use_case(tmp_path, downloader, synchronizer)
    result = use_case.execute("movie", "m-1", "es")
    os.rename(result, result.replace(".synced.vtt", ".vtt"))

    use_case.execute("movie", "m-1", "es")

    assert synchronizer.calls == 2


def test_peticiones_simultaneas_sincronizan_una_sola_vez(tmp_path):
    downloader, synchronizer = _Downloader(), _Synchronizer(delay=0.2)
    results = []
    threads = [
        threading.Thread(
            target=lambda: results.append(
                _use_case(tmp_path, downloader, synchronizer).execute("movie", "m-1", "es")
            )
        )
        for _ in range(3)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert (downloader.calls, synchronizer.calls) == (1, 1)
    assert len(results) == 3 and len(set(results)) == 1
