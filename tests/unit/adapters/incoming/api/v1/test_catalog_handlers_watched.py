"""Tests para is_watched en handlers del catálogo (TDD RED)."""
from unittest.mock import Mock, patch
from uuid import uuid4

import pytest
from src.catalog.domain.models import Serie

from src.catalog.adapters.incoming.catalog import (
    _list_movies,
    _list_recent_movies,
    _list_series,
    _movie_list_out,
    _serie_out,
)


TEST_UUID = str(uuid4())
TEST_USER_ID = str(uuid4())


class TestCatalogHandlersWatched:
    """Tests para is_watched en handlers de catálogo."""

    def _make_uow(self, movies=None, series=None):
        uow = Mock()
        uow.movies.list_paginated.return_value = (movies or [], len(movies or []))
        uow.movies.get_recent.return_value = movies or []
        uow.movies.get_by_id.return_value = None
        uow.movies.delete.return_value = True
        uow.series.list_paginated.return_value = (series or [], len(series or []))
        uow.series.search_paginated.return_value = ([], 0)
        uow.series.get_with_episodes.return_value = None
        uow.series.delete.return_value = True
        uow.progress.get_movie_progress_percents.return_value = {}
        return uow

    def _make_movie(self, id=None, title="Test Movie"):
        return Mock(
            id=id or TEST_UUID,
            title=title,
            year=2020,
            genre="Drama",
            poster="poster.jpg",
            has_poster=True,
            language="Spanish",
            created_at=None,
            thumbnail=None,
            duration=120,
            size=1000,
            imdb_id="tt123",
            plot="plot",
            director="dir",
            actors="act",
            imdb_rating=8.0,
            runtime=120,
            country="ES",
            awards="aw",
            box_office="bo",
            production="prod",
            codec="h264",
            resolution="1080p",
            is_optimized=False,
            metadata_source="local",
            trailer_url=None,
            optimized_profile=None,
        )

    def _make_serie(self, id=None, name="Test Serie"):
        return Serie(
            id=id or TEST_UUID,
            name=name,
            year_start=2020,
            year_end=None,
            path="/path",
            thumbnail=None,
            imdb_id="tt123",
            plot="plot",
            genre="Drama",
            creator="creator",
            actors="act",
            poster="poster.jpg",
            imdb_rating=8.0,
            total_seasons=1,
            trailer_url=None,
            created_at=None,
            episodes=[],
        )

    def _make_user(self):
        return Mock(
            id=TEST_USER_ID,
            email="test@test.com",
            username="testuser",
            roles=["ROLE_USER"],
            is_active=True,
            is_admin=Mock(return_value=False),
        )

    # ----- _list_movies -----

    def test_list_movies_without_user_defaults_is_watched_false(self):
        """Sin usuario autenticado, is_watched debe ser False."""
        movie = self._make_movie()
        uow = self._make_uow(movies=[movie])

        with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=Mock(
            get_movies_list=lambda *a, **k: None,
            set_movies_list=lambda *a, **k: None
        )):
            uow.progress.get_watched_movie_ids.return_value = set()
            res = _list_movies(limit=20, offset=0, uow=uow, current_user=None)

        assert res.items[0].is_watched is False

    def test_list_movies_with_user_populates_is_watched(self):
        """Con usuario, is_watched refleja si la película está completada."""
        movie1 = self._make_movie(id=TEST_UUID)
        movie2 = self._make_movie(id=str(uuid4()))
        uow = self._make_uow(movies=[movie1, movie2])

        watched_ids = {TEST_UUID}
        with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=Mock(
            get_movies_list=lambda *a, **k: None,
            set_movies_list=lambda *a, **k: None
        )):
            uow.progress.get_watched_movie_ids.return_value = watched_ids
            res = _list_movies(limit=20, offset=0, uow=uow, current_user=self._make_user())

        assert res.items[0].is_watched is True  # movie1 is watched
        assert res.items[1].is_watched is False  # movie2 not watched

    # ----- _list_recent_movies -----

    def test_list_recent_movies_with_user_populates_is_watched(self):
        """_list_recent_movies también popula is_watched."""
        movie = self._make_movie()
        uow = self._make_uow(movies=[movie])

        watched_ids = {TEST_UUID}
        with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=Mock(
            get_movies_recent=lambda *a, **k: None,
            set_movies_recent=lambda *a, **k: None
        )):
            uow.progress.get_watched_movie_ids.return_value = watched_ids
            res = _list_recent_movies(limit=5, uow=uow, current_user=self._make_user())

        assert res[0]["is_watched"] is True

    # ----- progreso (148) -----

    def test_list_movies_incluye_el_porcentaje_del_usuario(self):
        movie1 = self._make_movie(id=TEST_UUID)
        movie2 = self._make_movie(id=str(uuid4()))
        uow = self._make_uow(movies=[movie1, movie2])
        uow.progress.get_watched_movie_ids.return_value = set()
        uow.progress.get_movie_progress_percents.return_value = {TEST_UUID: 40}

        with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=Mock(
            get_movies_list=lambda *a, **k: None,
            set_movies_list=lambda *a, **k: None
        )):
            res = _list_movies(limit=20, offset=0, uow=uow, current_user=self._make_user())

        assert [item.progress_percent for item in res.items] == [40, 0]

    def test_list_recent_movies_incluye_el_porcentaje_del_usuario(self):
        uow = self._make_uow(movies=[self._make_movie()])
        uow.progress.get_watched_movie_ids.return_value = set()
        uow.progress.get_movie_progress_percents.return_value = {TEST_UUID: 40}

        with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=Mock(
            get_movies_recent=lambda *a, **k: None,
            set_movies_recent=lambda *a, **k: None
        )):
            res = _list_recent_movies(limit=5, uow=uow, current_user=self._make_user())

        assert res[0]["progress_percent"] == 40

    # ----- _list_series -----

    def test_list_series_with_user_populates_is_watched(self):
        """_list_series popula is_watched para series."""
        serie1 = self._make_serie(id=TEST_UUID, name="Serie 1")
        serie2 = self._make_serie(id=str(uuid4()), name="Serie 2")
        uow = self._make_uow(series=[serie1, serie2])

        watched_ids = {TEST_UUID}
        uow.progress.get_watched_serie_ids.return_value = watched_ids
        res = _list_series(limit=20, offset=0, uow=uow, current_user=self._make_user())

        assert res.items[0].is_watched is True
        assert res.items[1].is_watched is False