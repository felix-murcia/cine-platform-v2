"""Tests directos del handler admin_subtitles_auto_sync (cobertura Adapters)."""

from unittest.mock import Mock, AsyncMock, patch

import pytest

from adapters.incoming.api.v1.admin import admin_subtitles_auto_sync
from fastapi import HTTPException


class _FakeSession:
    pass


def _make_uow(entity=None):
    uow = Mock()
    uow.movies.get_by_id.return_value = entity
    return uow


def _make_entity(path="/tmp/video.mp4"):
    e = Mock()
    e.path = path
    return e


@pytest.mark.asyncio
async def test_admin_subtitles_auto_sync_exito():
    movie_id = "00000000-0000-0000-0000-000000000001"
    uow = _make_uow(entity=_make_entity())
    storage = Mock()

    with patch(
        "adapters.incoming.api.v1.admin.AutoSyncSubtitlesUseCase",
        return_value=Mock(execute=Mock(return_value="/tmp/synced.vtt")),
    ) as mock_uc:
        res = await admin_subtitles_auto_sync(
            payload=Mock(movie_id=movie_id),
            session=_FakeSession(),
            _admin=Mock(),
            _csrf=Mock(),
            uow=uow,
            storage=storage,
        )

    mock_uc.assert_called_once()
    assert res["success"] is True
    assert res["movie_id"] == movie_id
    assert res["media_type"] == "movie"
    assert res["language"] == "es"
    assert res["synced_path"] == "/tmp/synced.vtt"


@pytest.mark.asyncio
async def test_admin_subtitles_auto_sync_pelicula_no_encontrada():
    movie_id = "00000000-0000-0000-0000-000000000002"
    uow = _make_uow(entity=None)

    with pytest.raises(HTTPException) as exc:
        await admin_subtitles_auto_sync(
            payload=Mock(movie_id=movie_id),
            session=_FakeSession(),
            _admin=Mock(),
            _csrf=Mock(),
            uow=uow,
            storage=Mock(),
        )

    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_admin_subtitles_auto_sync_sync_fallo():
    movie_id = "00000000-0000-0000-0000-000000000003"
    uow = _make_uow(entity=_make_entity())

    with patch(
        "adapters.incoming.api.v1.admin.AutoSyncSubtitlesUseCase",
        return_value=Mock(execute=Mock(side_effect=RuntimeError("no subtitles"))),
    ):
        with pytest.raises(HTTPException) as exc:
            await admin_subtitles_auto_sync(
                payload=Mock(movie_id=movie_id),
                session=_FakeSession(),
                _admin=Mock(),
                _csrf=Mock(),
                uow=uow,
                storage=Mock(),
            )

    assert exc.value.status_code == 500
