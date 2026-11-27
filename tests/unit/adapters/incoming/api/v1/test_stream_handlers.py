"""Tests directos de los handlers del router stream.py (cobertura Adapters)."""

from unittest.mock import Mock, patch

import pytest
from src.player.adapters.incoming.stream import (
    auto_sync_subtitles,
    stream_media,
    stream_subtitles,
)
from src.player.adapters.outgoing.stream_token_service import StreamTokenError
from src.player.application.services.media_stream_service import PreparedStream

UUID_OK = "00000000-0000-0000-0000-000000000001"


def _claims(media_id=UUID_OK, media_type="movie"):
    c = Mock()
    c.media_id = media_id
    c.media_type = media_type
    return c


def _make_uow(entity=None):
    uow = Mock()
    uow.movies.get_by_id.return_value = entity
    uow.series.get_episode_by_id.return_value = entity
    return uow


def _make_entity(path="/tmp/video.mp4"):
    e = Mock()
    e.path = path
    return e


# ---------- stream_media ----------


def test_stream_media_tipo_invalido():
    with pytest.raises(Exception) as exc:
        stream_media(
            media_type="notatype",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(),
            storage=Mock(),
        )
    assert exc.value.status_code == 400


def test_stream_media_id_invalido():
    with pytest.raises(Exception) as exc:
        stream_media(
            media_type="movie",
            media_id="no-uuid",
            token="tok",
            uow=_make_uow(),
            storage=Mock(),
        )
    assert exc.value.status_code == 400


def test_stream_media_sin_token():
    with pytest.raises(Exception) as exc:
        stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token=None,
            uow=_make_uow(),
            storage=Mock(),
        )
    assert exc.value.status_code == 401


def test_stream_media_token_invalido():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            side_effect=StreamTokenError("bad"),
        ),
        pytest.raises(Exception) as exc,
    ):
        stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token="badtok",
            uow=_make_uow(),
            storage=Mock(),
        )
    assert exc.value.status_code == 401


def test_stream_media_token_no_coincide():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(media_id="otro", media_type="movie"),
        ),
        pytest.raises(Exception) as exc,
    ):
        stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(),
            storage=Mock(),
        )
    assert exc.value.status_code == 403


def test_stream_media_entidad_no_encontrada():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        pytest.raises(Exception) as exc,
    ):
        stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=None),
            storage=Mock(),
        )
    assert exc.value.status_code == 404


def test_stream_media_archivo_no_encontrado():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        pytest.raises(Exception) as exc,
    ):
        stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=_make_entity()),
            storage=Mock(resolve=Mock(return_value=None)),
        )
    assert exc.value.status_code == 404


def test_stream_media_exito():
    prepared = PreparedStream(
        status_code=200,
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": "4",
            "Content-Type": "video/mp4",
        },
        body=b"test",
    )
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        patch(
            "src.player.adapters.incoming.stream._stream_service.prepare_stream",
            return_value=prepared,
        ),
    ):
        res = stream_media(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=_make_entity()),
            storage=Mock(
                resolve=Mock(
                    return_value=Mock(
                        path="/tmp/video.mp4", size=4, mime_type="video/mp4"
                    )
                )
            ),
        )
    assert res.status_code == 200
    assert res.body == b"test"


# ---------- stream_subtitles ----------


def test_stream_subtitles_sin_subtitulos():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        patch(
            "src.player.adapters.incoming.stream.GetSubtitlesUseCase",
            return_value=Mock(execute=Mock(return_value=None)),
        ),
        pytest.raises(Exception) as exc,
    ):
        stream_subtitles(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=_make_entity()),
            storage=Mock(resolve=Mock(return_value="/tmp/video.mp4")),
        )
    assert exc.value.status_code == 404


# ---------- auto_sync_subtitles ----------


def test_auto_sync_no_se_pudo():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        patch(
            "src.player.adapters.incoming.stream.AutoSyncSubtitlesUseCase",
            return_value=Mock(execute=Mock(return_value=None)),
        ),
        pytest.raises(Exception) as exc,
    ):
        auto_sync_subtitles(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=_make_entity()),
            storage=Mock(resolve=Mock(return_value="/tmp/video.mp4")),
        )
    assert exc.value.status_code == 404


def test_auto_sync_exito():
    with (
        patch(
            "src.player.adapters.incoming.stream._token_service.verify",
            return_value=_claims(),
        ),
        patch(
            "src.player.adapters.incoming.stream.AutoSyncSubtitlesUseCase",
            return_value=Mock(execute=Mock(return_value="/tmp/synced.vtt")),
        ),
    ):
        res = auto_sync_subtitles(
            media_type="movie",
            media_id=UUID_OK,
            token="tok",
            uow=_make_uow(entity=_make_entity()),
            storage=Mock(resolve=Mock(return_value="/tmp/video.mp4")),
        )
    assert res["success"] is True
    assert "synced_path" not in res
