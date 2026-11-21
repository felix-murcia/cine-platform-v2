"""Characterization tests for SyncCatalogUseCase IMDb metadata mapper statics.

These tests lock the current contract used by sync and scripts/backfill_metadata.py.
They must remain green after mapper extraction.
"""

from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
from src.catalog.domain.models import Movie, Serie


def test_needs_backfill_movie_true_when_key_field_missing():
    movie = Movie(
        title="T", plot="p", genre="g", director="d", actors="a", imdb_rating=7.0
    )
    # runtime missing
    assert SyncCatalogUseCase._needs_backfill_movie(movie) is True


def test_needs_backfill_movie_false_when_all_key_fields_present():
    movie = Movie(
        title="T",
        plot="p",
        genre="g",
        director="d",
        actors="a",
        imdb_rating=7.0,
        runtime=120,
    )
    assert SyncCatalogUseCase._needs_backfill_movie(movie) is False


def test_needs_backfill_serie_true_when_key_field_missing():
    serie = Serie(name="S", plot="p", genre="g", creator="c", actors="a")
    # imdb_rating missing
    assert SyncCatalogUseCase._needs_backfill_serie(serie) is True


def test_needs_backfill_serie_false_when_all_key_fields_present():
    serie = Serie(
        name="S",
        plot="p",
        genre="g",
        creator="c",
        actors="a",
        imdb_rating=8.0,
    )
    assert SyncCatalogUseCase._needs_backfill_serie(serie) is False


def test_apply_fields_ignores_empty_values_and_missing_attrs_and_preserves_filled():
    movie = Movie(title="T", plot="existing")
    changed = SyncCatalogUseCase._apply_fields(
        movie,
        {
            "plot": "new plot",  # should not overwrite
            "genre": "Action",  # should fill
            "director": "N/A",  # ignored value
            "actors": "",  # ignored value
            "unknown_field": "x",  # missing attr
        },
    )
    assert changed is True
    assert movie.plot == "existing"
    assert movie.genre == "Action"
    assert movie.director is None
    assert movie.actors is None
    assert not hasattr(movie, "unknown_field")


def test_apply_fields_returns_false_when_nothing_changed():
    movie = Movie(title="T", plot="existing")
    changed = SyncCatalogUseCase._apply_fields(movie, {"plot": "new", "genre": "N/A"})
    assert changed is False
    assert movie.plot == "existing"


def test_apply_imdb_movie_maps_fields_and_parses_year_rating_runtime():
    movie = Movie(title="T")
    metadata = {
        "Plot": "Plot",
        "Genre": "Action",
        "Director": "Dir",
        "Actors": "A1",
        "Language": "EN",
        "Country": "US",
        "Awards": "None",
        "BoxOffice": "$1",
        "Production": "Studio",
        "Poster": "http://p",
        "Trailer": "http://t",
        "Year": "2024–2025",
        "imdbRating": "8.5",
        "Runtime": "120 min",
    }
    changed = SyncCatalogUseCase._apply_imdb_movie(movie, metadata)
    assert changed is True
    assert movie.plot == "Plot"
    assert movie.genre == "Action"
    assert movie.director == "Dir"
    assert movie.actors == "A1"
    assert movie.language == "EN"
    assert movie.country == "US"
    assert movie.awards == "None"
    assert movie.box_office == "$1"
    assert movie.production == "Studio"
    assert movie.poster == "http://p"
    # Characterization: mapping uses "trailer" key but Movie model has trailer_url;
    # _apply_fields skips missing attrs, so trailer_url remains unchanged here.
    assert movie.trailer_url is None
    assert movie.year == 2024
    assert movie.imdb_rating == 8.5
    assert movie.runtime == 120


def test_apply_imdb_movie_does_not_overwrite_existing_parsed_fields_or_invalid_values():
    movie = Movie(title="T", year=2000, imdb_rating=1.0, runtime=90)
    metadata = {
        "Year": "bad",
        "imdbRating": "N/A",
        "Runtime": "?? min",
        "Plot": "N/A",
    }
    changed = SyncCatalogUseCase._apply_imdb_movie(movie, metadata)
    assert changed is False
    assert movie.year == 2000
    assert movie.imdb_rating == 1.0
    assert movie.runtime == 90
    assert movie.plot is None


def test_apply_imdb_serie_maps_fields_and_parses_year_start_and_rating():
    serie = Serie(name="S")
    metadata = {
        "Plot": "Plot",
        "Genre": "Drama",
        "Director": "Creator Name",
        "Actors": "A1",
        "Poster": "http://p",
        "Trailer": "http://t",
        "Year": "2010–2015",
        "imdbRating": "9.1",
    }
    changed = SyncCatalogUseCase._apply_imdb_serie(serie, metadata)
    assert changed is True
    assert serie.plot == "Plot"
    assert serie.genre == "Drama"
    assert serie.creator == "Creator Name"
    assert serie.actors == "A1"
    assert serie.poster == "http://p"
    # Characterization: Serie has trailer_url attr, mapping targets trailer -> skipped.
    assert serie.trailer_url is None
    assert serie.year_start == 2010
    assert serie.imdb_rating == 9.1


def test_apply_imdb_serie_does_not_overwrite_existing_parsed_fields():
    serie = Serie(name="S", year_start=2001, imdb_rating=5.0)
    changed = SyncCatalogUseCase._apply_imdb_serie(
        serie, {"Year": "1999–2000", "imdbRating": "7.0"}
    )
    assert changed is False
    assert serie.year_start == 2001
    assert serie.imdb_rating == 5.0


def test_copy_movie_fields_copies_data_and_preserves_dest_id():
    dest = Movie(id="dest-id", title="Old")
    src = Movie(
        id="src-id",
        title="New",
        year=2024,
        path="/p",
        filename="f.mp4",
        thumbnail="thumb",
        duration=100,
        size=200,
        imdb_id="tt1",
        plot="plot",
        genre="g",
        director="dir",
        actors="a",
        poster="poster",
        imdb_rating=8.0,
        runtime=120,
        language="en",
        country="US",
        awards="aw",
        box_office="bo",
        production="prod",
        trailer_url="http://trailer",
        metadata_source="imdb",
        is_optimized=True,
        optimized_profile="p1",
        codec="h264",
        resolution="1080p",
    )

    SyncCatalogUseCase._copy_movie_fields(dest, src)

    assert dest.id == "dest-id"
    assert dest.title == "New"
    assert dest.year == 2024
    assert dest.path == "/p"
    assert dest.filename == "f.mp4"
    assert dest.thumbnail == "thumb"
    assert dest.duration == 100
    assert dest.size == 200
    assert dest.imdb_id == "tt1"
    assert dest.plot == "plot"
    assert dest.genre == "g"
    assert dest.director == "dir"
    assert dest.actors == "a"
    assert dest.poster == "poster"
    assert dest.imdb_rating == 8.0
    assert dest.runtime == 120
    assert dest.language == "en"
    assert dest.country == "US"
    assert dest.awards == "aw"
    assert dest.box_office == "bo"
    assert dest.production == "prod"
    assert dest.trailer_url == "http://trailer"
    assert dest.metadata_source == "imdb"
    assert dest.is_optimized is True
    assert dest.optimized_profile == "p1"
    assert dest.codec == "h264"
    assert dest.resolution == "1080p"
