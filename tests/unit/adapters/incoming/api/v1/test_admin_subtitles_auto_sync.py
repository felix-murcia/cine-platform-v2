"""Tests directos del handler admin_subtitles_auto_sync (cobertura Adapters)."""

from unittest.mock import Mock, AsyncMock, patch

import pytest

from src.administration.adapters.incoming.admin import admin_subtitles_auto_sync
from fastapi import HTTPException
from src.bootstrap.administration import subtitle_auto_sync


def _make_uow(entity=None):
    uow = Mock()
    uow.movies.get_by_id.return_value = entity
    return uow


def _make_entity(path="/tmp/video.mp4"):
    e = Mock()
    e.path = path
    return e


def test_admin_subtitles_auto_sync_exito():
    movie_id = "00000000-0000-0000-0000-000000000001"
    uow = _make_uow(entity=_make_entity())
    storage = Mock()

    with patch(
        "src.bootstrap.administration.AutoSyncSubtitlesUseCase",
        return_value=Mock(execute=Mock(return_value="/tmp/synced.vtt")),
    ) as mock_uc:
        res = admin_subtitles_auto_sync(
            payload=Mock(movie_id=movie_id),
            _admin=Mock(),
            _csrf=Mock(),
            uow=uow,
            auto_sync=subtitle_auto_sync(uow, storage),
        )

    mock_uc.assert_called_once()
    mock_uc.return_value.execute.assert_called_once_with(
        "movie", movie_id, "es", force=True
    )
    assert res["success"] is True
    assert res["movie_id"] == movie_id
    assert res["media_type"] == "movie"
    assert res["language"] == "es"
    assert "synced_path" not in res


def test_admin_subtitles_auto_sync_pelicula_no_encontrada():
    movie_id = "00000000-0000-0000-0000-000000000002"
    uow = _make_uow(entity=None)

    with pytest.raises(HTTPException) as exc:
        admin_subtitles_auto_sync(
            payload=Mock(movie_id=movie_id),
            _admin=Mock(),
            _csrf=Mock(),
            uow=uow,
            auto_sync=subtitle_auto_sync(uow, Mock()),
        )

    assert exc.value.status_code == 404


def test_admin_subtitles_auto_sync_sync_fallo():
    movie_id = "00000000-0000-0000-0000-000000000003"
    uow = _make_uow(entity=_make_entity())

    with patch(
        "src.bootstrap.administration.AutoSyncSubtitlesUseCase",
        return_value=Mock(execute=Mock(side_effect=RuntimeError("no subtitles"))),
    ):
        with pytest.raises(HTTPException) as exc:
            admin_subtitles_auto_sync(
                payload=Mock(movie_id=movie_id),
                _admin=Mock(),
                _csrf=Mock(),
                uow=uow,
                auto_sync=subtitle_auto_sync(uow, Mock()),
            )

    assert exc.value.status_code == 500
