"""Tests para el campo is_watched en los schemas del catálogo (TDD RED)."""
import pytest
from uuid import uuid4
from src.catalog.adapters.incoming.schemas import MovieListItemOut, SerieOut


TEST_UUID = str(uuid4())


class TestMovieListItemOutWatched:
    """Tests para MovieListItemOut con is_watched."""

    def test_is_watched_default_false(self):
        """is_watched debe ser False por defecto."""
        item = MovieListItemOut(id=TEST_UUID, title="Test Movie")
        assert item.is_watched is False

    def test_is_watched_explicit_true(self):
        """is_watched puede ser True explícitamente."""
        item = MovieListItemOut(id=TEST_UUID, title="Test Movie", is_watched=True)
        assert item.is_watched is True

    def test_is_watched_explicit_false(self):
        """is_watched puede ser False explícitamente."""
        item = MovieListItemOut(id=TEST_UUID, title="Test Movie", is_watched=False)
        assert item.is_watched is False


class TestSerieOutWatched:
    """Tests para SerieOut con is_watched."""

    def test_is_watched_default_false(self):
        """is_watched debe ser False por defecto en series."""
        serie = SerieOut(id=TEST_UUID, name="Test Serie")
        assert serie.is_watched is False

    def test_is_watched_explicit_true(self):
        """is_watched puede ser True explícitamente en series."""
        serie = SerieOut(id=TEST_UUID, name="Test Serie", is_watched=True)
        assert serie.is_watched is True