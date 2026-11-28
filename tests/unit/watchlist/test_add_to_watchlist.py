"""Tests unitarios para AddToWatchlistUseCase."""

from uuid import UUID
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
            user_id=UUID("91929289-9110-56df-947a-99a1a8136bbf"), media_type=MediaType.MOVIE, media_id=UUID("ca996425-384f-58b0-8c25-be950041619d")
        )
    return repo


class TestAddToWatchlistUseCase:
    def test_crea_item_cuando_no_esta_en_watchlist(self):
        repo = _repo(in_watchlist=False)
        uc = AddToWatchlistUseCase(repo)
        item = uc.execute("91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d")
        assert item is not None
        assert item.user_id == UUID("91929289-9110-56df-947a-99a1a8136bbf")
        assert item.media_type == MediaType.MOVIE
        assert item.media_id == UUID("ca996425-384f-58b0-8c25-be950041619d")
        repo.is_in_watchlist.assert_called_once_with("91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d")
        repo.save.assert_called_once()

    def test_retorna_none_cuando_ya_esta_en_watchlist(self):
        repo = _repo(in_watchlist=True)
        uc = AddToWatchlistUseCase(repo)
        assert uc.execute("91929289-9110-56df-947a-99a1a8136bbf", MediaType.SERIE, "ee3a6f02-6946-5243-bde8-81c2bd576ebe") is None
        repo.save.assert_not_called()

    def test_lanza_value_error_user_id_vacio(self):
        repo = _repo()
        uc = AddToWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute("", MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d")
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute(None, MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d")

    def test_lanza_value_error_media_id_vacio(self):
        repo = _repo()
        uc = AddToWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, "")
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, None)

    def test_retorna_none_en_carrera_insert_duplicado(self):
        repo = _repo(in_watchlist=False)
        repo.save.side_effect = WatchlistItemAlreadyExistsException(
            "91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d"
        )
        uc = AddToWatchlistUseCase(repo)
        assert uc.execute("91929289-9110-56df-947a-99a1a8136bbf", MediaType.MOVIE, "ca996425-384f-58b0-8c25-be950041619d") is None
