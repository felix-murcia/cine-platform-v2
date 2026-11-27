"""Tests directos de los handlers del router watchlist.py (cobertura Adapters)."""

from unittest.mock import Mock, patch
from uuid import UUID

import pytest

from src.watchlist.adapters.incoming.watchlist import (
    _history_out,
    _watchlist_item_out,
    add_favorite,
    add_to_watchlist,
    is_favorite_me,
    is_in_watchlist_me,
    list_favorites_me,
    list_watch_history_me,
    record_watch_history,
    remove_favorite_me,
    remove_from_watchlist_me,
)
from src.shared.kernel import MediaType
from src.user.domain.models import User


UUID1 = UUID(int=1)


def _make_user():
    return User(id=UUID1, email="a@b.c", username="ana")


def _make_uow():
    uow = Mock()
    uow.watch_history.find_by_user.return_value = []
    uow.watch_history.find_by_user.return_value = []
    uow.favorites.find_by_user.return_value = []
    uow.favorites.is_favorite.return_value = False
    uow.watchlist.is_in_watchlist.return_value = False
    return uow


class _Req:
    def __init__(self, user_id_query=None):
        self.query_params = {}
        if user_id_query is not None:
            self.query_params["user_id"] = user_id_query


# ---------- history ----------

def test_list_watch_history_me():
    uow = _make_uow()
    res = list_watch_history_me(current_user=_make_user(), uow=uow)
    assert res == []


def test_record_watch_history_exito():
    uow = _make_uow()
    saved = Mock()
    saved.id = UUID1
    saved.user_id = UUID1
    saved.media_type = MediaType.MOVIE
    saved.media_id = "m1"
    saved.duration_watched = 10
    saved.watch_date = None
    with patch("src.watchlist.adapters.incoming.watchlist.RecordWatchHistoryUseCase",
               return_value=Mock(execute=Mock(return_value=saved))):
        res = record_watch_history(request=_Req(), media_type="movie", media_id="m1",
                                   duration_watched=10, current_user=_make_user(), uow=uow)
    assert res.media_type == MediaType.MOVIE


def test_record_watch_history_user_id_query_rechazado():
    uow = _make_uow()
    with pytest.raises(Exception) as exc:
        record_watch_history(request=_Req(user_id_query="x"), media_type="movie",
                             media_id="m1", current_user=_make_user(), uow=uow)
    assert exc.value.status_code == 400


# ---------- favorites ----------

def test_list_favorites_me():
    uow = _make_uow()
    res = list_favorites_me(current_user=_make_user(), uow=uow)
    assert res == []


def test_is_favorite_me():
    uow = _make_uow()
    res = is_favorite_me(media_type="movie", media_id="m1", current_user=_make_user(), uow=uow)
    assert res == {"favorite": False}


def test_add_favorite_conflicto():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.AddFavoriteUseCase",
               return_value=Mock(execute=Mock(return_value=None))):
        with pytest.raises(Exception) as exc:
            add_favorite(request=_Req(), payload=Mock(media_type="movie", media_id="m1"),
                         current_user=_make_user(), uow=uow)
    assert exc.value.status_code == 409


def test_add_favorite_exito():
    uow = _make_uow()
    fav = Mock(id=UUID1, user_id=UUID1, media_type=MediaType.MOVIE, media_id="m1", created_at=None)
    with patch("src.watchlist.adapters.incoming.watchlist.AddFavoriteUseCase",
               return_value=Mock(execute=Mock(return_value=fav))):
        res = add_favorite(request=_Req(), payload=Mock(media_type="movie", media_id="m1"),
                           current_user=_make_user(), uow=uow)
    assert res.user_id == str(UUID1)


def test_remove_favorite_me_not_found():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.RemoveFavoriteUseCase",
               return_value=Mock(execute=Mock(return_value=False))):
        with pytest.raises(Exception) as exc:
            remove_favorite_me(media_type="movie", media_id="m1",
                               current_user=_make_user(), uow=uow)
    assert exc.value.status_code == 404


def test_remove_favorite_me_exito():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.RemoveFavoriteUseCase",
               return_value=Mock(execute=Mock(return_value=True))):
        res = remove_favorite_me(media_type="movie", media_id="m1",
                                 current_user=_make_user(), uow=uow)
    assert res is None


# ---------- watchlist ----------

def test_is_in_watchlist_me():
    uow = _make_uow()
    res = is_in_watchlist_me(media_type="movie", media_id="m1",
                             current_user=_make_user(), uow=uow)
    assert res == {"in_watchlist": False}


def test_add_to_watchlist_conflicto():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.AddToWatchlistUseCase",
               return_value=Mock(execute=Mock(return_value=None))):
        with pytest.raises(Exception) as exc:
            add_to_watchlist(request=_Req(), payload=Mock(media_type="movie", media_id="m1"),
                             current_user=_make_user(), uow=uow)
    assert exc.value.status_code == 409


def test_add_to_watchlist_exito():
    uow = _make_uow()
    item = Mock(id=UUID1, user_id=UUID1, media_type=MediaType.MOVIE, media_id="m1", created_at=None)
    with patch("src.watchlist.adapters.incoming.watchlist.AddToWatchlistUseCase",
               return_value=Mock(execute=Mock(return_value=item))):
        res = add_to_watchlist(request=_Req(), payload=Mock(media_type="movie", media_id="m1"),
                               current_user=_make_user(), uow=uow)
    assert res["media_type"] == "movie"


def test_remove_from_watchlist_me_not_found():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.RemoveFromWatchlistUseCase",
               return_value=Mock(execute=Mock(return_value=False))):
        with pytest.raises(Exception) as exc:
            remove_from_watchlist_me(media_type="movie", media_id="m1",
                                     current_user=_make_user(), uow=uow)
    assert exc.value.status_code == 404


def test_remove_from_watchlist_me_exito():
    uow = _make_uow()
    with patch("src.watchlist.adapters.incoming.watchlist.RemoveFromWatchlistUseCase",
               return_value=Mock(execute=Mock(return_value=True))):
        res = remove_from_watchlist_me(media_type="movie", media_id="m1",
                                       current_user=_make_user(), uow=uow)
    assert res is None


# ---------- helpers ----------

def test_history_out():
    h = Mock(id=UUID1, user_id=UUID1, media_type=MediaType.MOVIE, media_id="m1",
             duration_watched=10, watch_date=None)
    out = _history_out(h)
    assert out.media_type == MediaType.MOVIE


def test_watchlist_item_out():
    item = Mock(id=UUID1, user_id=UUID1, media_type=MediaType.SERIE, media_id="s1", created_at=None)
    out = _watchlist_item_out(item)
    assert out["media_type"] == "serie"
