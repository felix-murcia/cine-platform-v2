"""Tests directos de los handlers del router catalog.py (cobertura Adapters)."""

from unittest.mock import Mock, patch

import pytest
from fastapi import Request, Response

from adapters.incoming.api.v1.catalog import (
    _episode_out,
    _list_movies,
    _list_recent_movies,
    _list_series,
    _movie_list_out,
    _movie_out,
    _serie_out,
    create_movie,
    create_serie,
    delete_movie,
    delete_serie,
    filter_movies,
    get_movie,
    get_movie_poster,
    get_serie,
    list_movies,
    list_movies_by_genre,
    list_recent_movies,
    list_series,
    list_series_by_genre,
    search_movies,
    search_series,
    update_movie,
    update_serie,
)
from src.shared.exceptions import NotFoundException


UUID1 = "00000000-0000-0000-0000-000000000001"


def _make_uow():
    uow = Mock()
    uow.movies.list_paginated.return_value = ([], 0)
    uow.movies.get.return_value = None
    uow.movies.search_paginated.return_value = ([], 0)
    uow.movies.filter_movies.return_value = ([], 0)
    uow.movies.get_recent.return_value = []
    uow.movies.get_by_id.return_value = None
    uow.movies.delete.return_value = True
    uow.series.list_paginated.return_value = ([], 0)
    uow.series.search_paginated.return_value = ([], 0)
    uow.series.get_with_episodes.return_value = None
    uow.series.delete.return_value = True
    return uow


def _make_request():
    request = Mock(spec=Request)
    request.headers = {}
    return request


def _make_cache(hit=None):
    cache = Mock()
    cache.get_movies_list.return_value = hit
    cache.get_movies_recent.return_value = None
    cache.get_movies_by_genre.return_value = None
    cache.get_series_by_genre.return_value = None
    return cache


class MovieLike:
    def __init__(self, **kw):
        self.__dict__.update(kw)


# ---------- helpers ----------

def test_movie_out():
    m = MovieLike(id=UUID1, title="T", year=2000, path="/p", filename="f",
                  thumbnail=None, duration=100, size=10, imdb_id="tt1",
                  plot="p", genre="g", director="d", actors="a", poster="poster",
                  imdb_rating=8.0, runtime=100, language="es", country="AR",
                  awards="w", box_office="b", production="pr", codec="c",
                  resolution="1080p", is_optimized=False, metadata_source="local",
                  created_at=None, trailer_url=None, optimized_profile=None)
    out = _movie_out(m)
    assert out.title == "T"


def test_movie_list_out():
    m = MovieLike(id=UUID1, title="T", year=2000, genre="g", has_poster=True,
                  language="es", created_at=None)
    out = _movie_list_out(m)
    assert out["title"] == "T"
    assert out["has_poster"] is True


def test_episode_out():
    ep = MovieLike(id=UUID1, serie_id="s1", season=1, episode_number=1, title="E",
                   path="/p", filename="f", thumbnail=None, duration=None,
                   size=None, imdb_id=None, plot=None, aired_date=None,
                   codec=None, resolution=None, is_optimized=False)
    out = _episode_out(ep)
    assert out["title"] == "E"


def test_serie_out():
    s = MovieLike(id=UUID1, name="S", year_start=2000, year_end=None, path="/p",
                  thumbnail=None, imdb_id=None, plot=None, genre=None,
                  creator=None, actors=None, poster=None, imdb_rating=None,
                  total_seasons=1, trailer_url=None, created_at=None, episodes=[])
    out = _serie_out(s)
    assert out.name == "S"


# ---------- list_movies ----------

def test_list_movies_cache_hit_exception_branch():
    uow = _make_uow()
    cache = _make_cache(hit={"items": [], "total": 0, "limit": 10, "offset": 0})
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache), patch(
        "adapters.incoming.api.v1.catalog.MovieListPage.model_validate",
        side_effect=Exception("boom"),
    ):
        res = _list_movies(limit=10, offset=0, uow=uow, current_user=None)
    assert res is not None


def test_list_movies_cache_set_exception():
    uow = _make_uow()
    cache = _make_cache(hit=None)
    cache.set_movies_list.side_effect = Exception("boom")
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = _list_movies(limit=10, offset=0, uow=uow, current_user=None)
    assert res.total == 0


# ---------- list_recent_movies ----------

def test_list_recent_movies_cache_hit():
    uow = _make_uow()
    cached = [{"title": "T"}]
    cache = _make_cache()
    cache.get_movies_recent.return_value = cached
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = _list_recent_movies(limit=5, uow=uow, current_user=None)
    assert res == [{"title": "T", "is_watched": False}]


def test_list_recent_movies_cache_set_exception():
    uow = _make_uow()
    cache = _make_cache()
    cache.set_movies_recent.side_effect = Exception("boom")
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = _list_recent_movies(limit=5, uow=uow, current_user=None)
    assert res == []


# ---------- get_movie_poster ----------

def _patch_get_movie_detail(return_value=None, side_effect=None):
    mock_uc = Mock()
    if side_effect is not None:
        mock_uc.execute.side_effect = side_effect
    else:
        mock_uc.execute.return_value = return_value
    return patch("adapters.incoming.api.v1.catalog.GetMovieDetailUseCase",
                 return_value=mock_uc)


def test_get_movie_poster_not_found():
    uow = _make_uow()
    request = _make_request()
    with _patch_get_movie_detail(side_effect=NotFoundException("no")):
        with pytest.raises(Exception) as exc:
            get_movie_poster("1", request, uow=uow)
    assert exc.value.status_code == 404


def test_get_movie_poster_value_error():
    uow = _make_uow()
    request = _make_request()
    with _patch_get_movie_detail(side_effect=ValueError("bad")):
        with pytest.raises(Exception) as exc:
            get_movie_poster("1", request, uow=uow)
    assert exc.value.status_code == 400


def test_get_movie_poster_sin_poster():
    uow = _make_uow()
    request = _make_request()
    movie = MovieLike(poster=None)
    with _patch_get_movie_detail(movie):
        with pytest.raises(Exception) as exc:
            get_movie_poster("1", request, uow=uow)
    assert exc.value.status_code == 404


def test_get_movie_poster_exito():
    uow = _make_uow()
    request = _make_request()
    # Valid base64 data URL for a 1x1 pixel AVIF
    valid_poster = "data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWYAAAABhml2ZAAAACBtb292AAAAYW1kYXQA"
    movie = MovieLike(poster=valid_poster)
    with _patch_get_movie_detail(movie):
        res = get_movie_poster("1", request, uow=uow)
    assert isinstance(res, Response)


# ---------- list_movies_by_genre ----------

def test_list_movies_by_genre_cache_hit():
    uow = _make_uow()
    cache = _make_cache()
    cache.get_movies_by_genre.return_value = {"Acción": []}
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = list_movies_by_genre(uow=uow)
    assert res == {"Acción": []}


def test_list_movies_by_genre_cache_set_exception():
    uow = _make_uow()
    cache = _make_cache()
    cache.set_movies_by_genre.side_effect = Exception("boom")
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = list_movies_by_genre(uow=uow)
    assert res == {}


# ---------- list_series_by_genre ----------

def test_list_series_by_genre_cache_hit():
    uow = _make_uow()
    cache = _make_cache()
    cache.get_series_by_genre.return_value = {"Drama": []}
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache):
        res = list_series_by_genre(uow=uow)
    assert res == {"Drama": []}


def test_list_series_by_genre_cache_set_exception():
    uow = _make_uow()
    cache = _make_cache()
    cache.set_series_by_genre.side_effect = Exception("boom")
    with patch("adapters.incoming.api.v1.catalog.catalog_cache", return_value=cache), patch(
        "adapters.incoming.api.v1.catalog.ListSeriesByGenreUseCase",
        return_value=Mock(execute=Mock(return_value={})),
    ):
        res = list_series_by_genre(uow=uow)
    assert res == {}


# ---------- get_movie ----------

def test_get_movie_not_found():
    uow = _make_uow()
    with _patch_get_movie_detail(side_effect=NotFoundException("no")):
        with pytest.raises(Exception) as exc:
            get_movie("1", uow=uow)
    assert exc.value.status_code == 404


def test_get_movie_value_error():
    uow = _make_uow()
    with _patch_get_movie_detail(side_effect=ValueError("bad")):
        with pytest.raises(Exception) as exc:
            get_movie("1", uow=uow)
    assert exc.value.status_code == 400


# ---------- create_movie ----------

def test_create_movie_cache_invalidate_exception():
    uow = _make_uow()
    movie = MovieLike(title="T", path="/p")
    mock_uc = Mock()
    mock_uc.execute.return_value = movie
    with patch("adapters.incoming.api.v1.catalog.CreateMovieUseCase",
               return_value=mock_uc), patch(
                "adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        res = create_movie(Mock(), uow=uow)
    assert res.title == "T"


# ---------- update_movie ----------

def test_update_movie_cache_invalidate_exception():
    uow = _make_uow()
    movie = MovieLike(title="T", path="/p")
    mock_uc = Mock()
    mock_uc.execute.return_value = movie
    with patch("adapters.incoming.api.v1.catalog.UpdateMovieUseCase",
               return_value=mock_uc), patch(
                "adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        res = update_movie("1", Mock(), uow=uow)
    assert res.title == "T"


# ---------- delete_movie ----------

def test_delete_movie_not_found():
    uow = _make_uow()
    uow.movies.delete.return_value = False
    with pytest.raises(Exception) as exc:
        delete_movie("1", uow=uow)
    assert exc.value.status_code == 404


def test_delete_movie_cache_invalidate_exception():
    uow = _make_uow()
    with patch("adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        res = delete_movie("1", uow=uow)
    assert res is None


# ---------- list_series / search_series ----------

def test_list_series():
    uow = _make_uow()
    s = MovieLike(id=UUID1, name="S", year_start=2000, year_end=None, path="/p",
                  thumbnail=None, imdb_id=None, plot=None, genre=None,
                  creator=None, actors=None, poster=None, imdb_rating=None,
                  total_seasons=1, trailer_url=None, created_at=None, episodes=[])
    uow.series.list_paginated.return_value = ([s], 1)
    res = _list_series(limit=10, offset=0, uow=uow, current_user=None)
    assert res.total == 1


def test_search_series():
    uow = _make_uow()
    s = MovieLike(id=UUID1, name="S", year_start=2000, year_end=None, path="/p",
                  thumbnail=None, imdb_id=None, plot=None, genre=None,
                  creator=None, actors=None, poster=None, imdb_rating=None,
                  total_seasons=1, trailer_url=None, created_at=None, episodes=[])
    uow.series.search_paginated.return_value = ([s], 1)
    res = search_series(q="x", limit=10, offset=0, uow=uow)
    assert res.total == 1


# ---------- get_serie ----------

def test_get_serie_not_found():
    uow = _make_uow()
    uow.series.get_with_episodes.return_value = None
    with pytest.raises(Exception) as exc:
        get_serie("1", uow=uow)
    assert exc.value.status_code == 404


# ---------- create_serie ----------

def _make_serie(**kw):
    base = dict(id=UUID1, name="S", year_start=2000, year_end=None, path="/p",
                thumbnail=None, imdb_id=None, plot=None, genre=None,
                creator=None, actors=None, poster=None, imdb_rating=None,
                total_seasons=1, trailer_url=None, created_at=None, episodes=[])
    base.update(kw)
    # Return a proper mock that behaves like a Serie domain model
    from src.catalog.domain.models import Serie
    return Serie(**base)


def test_create_serie_cache_invalidate_exception():
    uow = _make_uow()
    serie = _make_serie()
    mock_uc = Mock()
    mock_uc.execute.return_value = serie
    with patch("adapters.incoming.api.v1.catalog.CreateSerieUseCase",
               return_value=mock_uc), patch(
                "adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        from adapters.incoming.api.v1.schemas import SerieCreate
        payload = SerieCreate(name="S", year_start=2000, path="/p")
        res = create_serie(payload, uow=uow)
    assert res.name == "S"


# ---------- update_serie ----------

def test_update_serie_cache_invalidate_exception():
    uow = _make_uow()
    serie = _make_serie()
    mock_uc = Mock()
    mock_uc.execute.return_value = serie
    with patch("adapters.incoming.api.v1.catalog.UpdateSerieUseCase",
               return_value=mock_uc), patch(
                "adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        from adapters.incoming.api.v1.schemas import SerieUpdate
        payload = SerieUpdate(name="S")
        res = update_serie("1", payload, uow=uow)
    assert res.name == "S"


# ---------- delete_serie ----------

def test_delete_serie_not_found():
    uow = _make_uow()
    uow.series.delete.return_value = False
    with pytest.raises(Exception) as exc:
        delete_serie("1", uow=uow)
    assert exc.value.status_code == 404


def test_delete_serie_cache_invalidate_exception():
    uow = _make_uow()
    with patch("adapters.incoming.api.v1.catalog.catalog_cache") as mock_cache:
        mock_cache.return_value.invalidate_all.side_effect = Exception("boom")
        res = delete_serie("1", uow=uow)
    assert res is None
