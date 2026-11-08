"""Tests unitarios para RemoveFromWatchlistUseCase."""

from unittest.mock import Mock

import pytest

from src.watchlist.application.use_cases.remove_from_watchlist import (
    RemoveFromWatchlistUseCase,
)
from src.watchlist.domain.models import MediaType


def _repo(deleted=True):
    repo = Mock()
    repo.delete.return_value = deleted
    return repo


class TestRemoveFromWatchlistUseCase:
    def test_retorna_true_cuando_se_elimina(self):
        repo = _repo(deleted=True)
        uc = RemoveFromWatchlistUseCase(repo)
        assert uc.execute("u1", MediaType.MOVIE, "m1") is True
        repo.delete.assert_called_once_with("u1", MediaType.MOVIE, "m1")

    def test_retorna_false_cuando_no_existia(self):
        repo = _repo(deleted=False)
        uc = RemoveFromWatchlistUseCase(repo)
        assert uc.execute("u1", MediaType.SERIE, "s1") is False

    def test_lanza_value_error_user_id_vacio(self):
        repo = _repo()
        uc = RemoveFromWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute("", MediaType.MOVIE, "m1")
        with pytest.raises(ValueError, match="user_id no puede estar vac\u00edo"):
            uc.execute(None, MediaType.MOVIE, "m1")

    def test_lanza_value_error_media_id_vacio(self):
        repo = _repo()
        uc = RemoveFromWatchlistUseCase(repo)
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("u1", MediaType.MOVIE, "")
        with pytest.raises(ValueError, match="media_id no puede estar vac\u00edo"):
            uc.execute("u1", MediaType.MOVIE, None)
