"""Tests unitarios para AddToWatchlistUseCase."""

from unittest.mock import Mock

import pytest

from src.watchlist.application.use_cases.add_to_watchlist import AddToWatchlistUseCase
from src.watchlist.domain.exceptions import WatchlistItemAlreadyExistsException
from src.watchlist.domain.models import MediaType, WatchlistItem


def _repo(in_watchlist=False, save_raises=False):
    repo = Mock()
    repo.is_in_watchlist.return_value = in_watchlist
    if save_raises:
        repo.save.side_effect = WatchlistItemAlreadyExistsException()
    else:
        repo.save.return_value = WatchlistItem(
            user_id="u1", media_type=MediaType.MOVIE, media_id="m1"
        )
    return repo


class TestAddToWatchlistUseCase:
    def test_crea_item_cuando_no_esta_en_watchlist(self):
        repo = _repo(in_watchlist=False)
        uc = AddToWatchlistUseCase(repo)
        item = uc.execute("u1", MediaType.MOVIE, "m1")
        assert item is not None
        assert item.user_id == "u1"
        assert item.media_type == MediaType.MOVIE
        assert item.media_id == "m1"
        repo.is_in_watchlist.assert_called_once_with("u1", MediaType.MOVIE, "m1")
        repo.save.assert_called_once()

    def test_retorna_none_cuando_ya_esta_en_watchlist(self):
        repo = _repo(in_watchlist=True)
        uc = AddToWatchlistUseCase(repo)
        assert uc.execute("u1", MediaType.SERIE, "s1") is None
        repo.save.assert_not_called()

    def test_lanza_value_error_user_id_vacio(self):
        repo = _repo()
        uc = AddToWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute("", MediaType.MOVIE, "m1")
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute(None, MediaType.MOVIE, "m1")

    def test_lanza_value_error_media_id_vacio(self):
        repo = _repo()
        uc = AddToWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("u1", MediaType.MOVIE, "")
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("u1", MediaType.MOVIE, None)

    def test_retorna_none_en_carrera_insert_duplicado(self):
        repo = _repo(in_watchlist=False)
        repo.save.side_effect = WatchlistItemAlreadyExistsException(
            "u1", MediaType.MOVIE, "m1"
        )
        uc = AddToWatchlistUseCase(repo)
        assert uc.execute("u1", MediaType.MOVIE, "m1") is None
