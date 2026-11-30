"""Errores de la sincronización automática de subtítulos."""

import logging
from unittest.mock import MagicMock

import pytest
from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)
from src.shared.exceptions import NotFoundException


def _use_case(files=None):
    uow, storage = MagicMock(), MagicMock()
    uow.movies.get_by_id.return_value.path = "p.mkv"
    storage.resolve.return_value.path = "/m/p.mkv"
    return (
        AutoSyncSubtitlesUseCase(
            uow, storage, MagicMock(), MagicMock(), "/c", files or MagicMock()
        ),
        uow,
        storage,
    )


@pytest.mark.parametrize("missing", ["entity", "file"])
def test_contenido_inexistente_es_not_found(missing):
    use_case, uow, storage = _use_case()
    if missing == "entity":
        uow.movies.get_by_id.return_value = None
    else:
        storage.resolve.return_value = None

    with pytest.raises(NotFoundException):
        use_case.execute("movie", "m")


def test_un_temporal_que_no_se_borra_queda_registrado(caplog):
    files = MagicMock()
    files.exists.side_effect = lambda path: not path.endswith(".synced.vtt")
    files.remove.side_effect = OSError("ocupado")
    use_case, _, _ = _use_case(files)

    with caplog.at_level(logging.WARNING):
        use_case.execute("movie", "m")

    assert "ocupado" in caplog.text
