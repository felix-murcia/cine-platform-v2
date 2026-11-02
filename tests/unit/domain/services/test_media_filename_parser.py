"""Tests unitarios para MediaFilenameParser."""

from src.catalog.domain.services.media_filename_parser import MediaFilenameParser, MovieMetadata, EpisodeMetadata


def test_parse_movie_basic():
    """Prueba parseo básico de película."""
    result = MediaFilenameParser.parse_movie("Black-Mountain-Side-(2021)-optimized.mp4")
    assert result.title == "Black Mountain Side"
    assert result.year == 2021
    assert result.is_optimized is True


def test_parse_movie_without_optimized():
    """Prueba película sin sufijo optimized."""
    result = MediaFilenameParser.parse_movie("Cold-Cross-(2025).mkv")
    assert result.title == "Cold Cross"
    assert result.year == 2025
    assert result.is_optimized is False


def test_parse_movie_no_year():
    """Prueba película sin año en paréntesis."""
    result = MediaFilenameParser.parse_movie("The-Last-Gunfight-(2025)-optimized.mp4")
    assert result.title == "The Last Gunfight"
    assert result.year == 2025
    assert result.is_optimized is True


def test_parse_episode_basic():
    """Prueba parseo básico de episodio."""
    result = MediaFilenameParser.parse_episode("The-Strain-S04E01-serie.mkv")
    assert result.serie_title == "The Strain"
    assert result.season == 4
    assert result.episode == 1
    assert result.is_serie is True


def test_parse_episode_with_spaces():
    """Prueba episodio con espacios en el título de serie."""
    result = MediaFilenameParser.parse_episode("The-Strain - S04E01 - serie.mkv")
    assert result.serie_title == "The Strain"
    assert result.season == 4
    assert result.episode == 1
    assert result.is_serie is True


def test_parse_movie_no_match():
    """Prueba que no falle con nombres no coincidentes."""
    result = MediaFilenameParser.parse_movie("not-a-movie-file.txt")
    assert result.title == "not a movie file"
    assert result.year is None
    assert result.is_optimized is False


def test_parse_episode_no_match():
    """Prueba que no falle con nombres no coincidentes."""
    result = MediaFilenameParser.parse_episode("not-an-episode-file.txt")
    assert result is None


def test_is_movie_file():
    """Prueba detección de archivos de película."""
    assert MediaFilenameParser.is_movie_file("test-(2024)-optimized.mp4")
    assert MediaFilenameParser.is_movie_file("test-(2024).mkv")
    assert not MediaFilenameParser.is_movie_file("not-a-movie-file.txt")


def test_is_episode_file():
    """Prueba detección de archivos de episodio."""
    assert MediaFilenameParser.is_episode_file("test-S01E01.mkv")
    assert MediaFilenameParser.is_episode_file("test-S01E02.mkv")
    assert not MediaFilenameParser.is_episode_file("not-an-episode-file.txt")