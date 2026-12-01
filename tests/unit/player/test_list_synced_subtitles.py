"""Hallazgo 153: qué películas tienen subtítulos sincronizados."""

from unittest.mock import MagicMock
from uuid import uuid4

from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)
from src.player.application.use_cases.list_synced_subtitles import (
    ListSyncedSubtitlesUseCase,
)


def test_lista_solo_las_peliculas_con_su_vtt_sincronizado():
    movies, storage, files = MagicMock(), MagicMock(), MagicMock()
    movies.list_all.return_value = [
        MagicMock(id=name, path=f"{name}.mp4")
        for name in ("sincronizada", "pendiente", "sin-fichero")
    ]
    storage.resolve.side_effect = lambda path: (
        None if path.startswith("sin-fichero") else MagicMock(path=f"/m/{path}")
    )
    # La ruta es la misma que escribe la sincronización.
    sync_uow = MagicMock()
    synced_path = AutoSyncSubtitlesUseCase(
        sync_uow, storage, MagicMock(), MagicMock(), "/c", MagicMock()
    )
    sync_uow.movies.get_by_id.return_value.path = "sincronizada.mp4"
    written = synced_path.execute("movie", "sincronizada")
    files.exists.side_effect = lambda path: path == written

    result = ListSyncedSubtitlesUseCase(movies, storage, "/c", files).execute()

    assert result == ["sincronizada"]


def test_los_identificadores_salen_como_texto():
    movie_id = uuid4()
    movies = MagicMock()
    movies.list_all.return_value = [MagicMock(id=movie_id, path="a.mp4")]

    storage = MagicMock()
    storage.resolve.return_value.path = "/m/a.mp4"

    result = ListSyncedSubtitlesUseCase(movies, storage, "/c", MagicMock())

    assert result.execute() == [str(movie_id)]
