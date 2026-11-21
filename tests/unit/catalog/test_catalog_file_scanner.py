"""Characterization tests for filesystem discovery/classification behavior.

Locks current SyncCatalogUseCase behavior before CatalogFileScanner extraction.
"""

from unittest.mock import AsyncMock, Mock, patch

from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser


def _make_use_case(movies_folder="/test/movies", series_folder="/test/series"):
    return SyncCatalogUseCase(
        movie_reader=Mock(),
        movie_writer=Mock(),
        serie_reader=Mock(),
        serie_writer=Mock(),
        metadata_provider=AsyncMock(),
        poster_service=Mock(),
        filename_parser=MediaFilenameParser(),
        movies_folder=movies_folder,
        series_folder=series_folder,
    )


def test_find_all_video_files_returns_empty_and_warns_when_base_path_missing():
    use_case = _make_use_case()

    with patch(
        "src.catalog.application.services.catalog_file_scanner.logger"
    ) as mock_logger:
        assert use_case._find_all_video_files("") == []
        assert use_case._find_all_video_files(None) == []

    assert mock_logger.warning.call_count == 2


def test_find_all_video_files_returns_empty_and_warns_when_path_not_exists():
    use_case = _make_use_case()

    with (
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.path.exists",
            return_value=False,
        ),
        patch(
            "src.catalog.application.services.catalog_file_scanner.logger"
        ) as mock_logger,
    ):
        files = use_case._find_all_video_files("/test/movies")

    assert files == []
    mock_logger.warning.assert_called_once()


def test_find_all_video_files_includes_nested_subdirectories_and_ignores_root():
    use_case = _make_use_case()
    walk_return = [
        ("/test/movies", ["action"], ["root.mp4"]),
        ("/test/movies/action", ["sub"], ["a.mp4", "note.txt"]),
        ("/test/movies/action/sub", [], ["b.mkv"]),
        ("/test/movies/empty", [], []),
    ]

    with (
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.walk",
            return_value=iter(walk_return),
        ),
    ):
        files = use_case._find_all_video_files("/test/movies")

    assert files == [
        "/test/movies/action/a.mp4",
        "/test/movies/action/sub/b.mkv",
    ]


def test_extract_category_from_path_returns_first_relative_component_for_nested_path():
    use_case = _make_use_case(movies_folder="/test/movies")
    assert (
        use_case._extract_category_from_path("/test/movies/action/sub/movie.mp4")
        == "action"
    )


def test_extract_category_from_path_returns_none_without_movies_folder():
    use_case = _make_use_case(movies_folder=None)
    assert use_case._extract_category_from_path("/test/movies/action/movie.mp4") is None


def test_extract_category_from_path_preserves_outside_root_relpath_behavior():
    use_case = _make_use_case(movies_folder="/test/movies")
    # Current behavior: relpath yields ../.. form; first component is preserved.
    assert use_case._extract_category_from_path("/other/place/movie.mp4") == ".."


def test_catalog_file_scanner_direct_api():
    from src.catalog.application.services.catalog_file_scanner import CatalogFileScanner

    scanner = CatalogFileScanner(movies_folder="/test/movies")
    assert scanner.is_video_file("movie.MKV") is True
    assert scanner.is_video_file("movie.txt") is False
    assert (
        scanner.extract_category_from_path("/test/movies/action/movie.mp4") == "action"
    )

    with (
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.walk",
            return_value=iter(
                [
                    ("/test/movies", ["action"], ["root.mp4"]),
                    ("/test/movies/action", [], ["ok.mp4", "skip.txt"]),
                ]
            ),
        ),
    ):
        assert scanner.find_all_video_files("/test/movies") == [
            "/test/movies/action/ok.mp4"
        ]


def test_find_all_video_files_respects_is_video_file_wrapper_seam():
    use_case = _make_use_case()
    use_case._is_video_file = staticmethod(lambda f: f.endswith(".mp4"))
    walk_return = [
        ("/test/movies", ["action"], []),
        ("/test/movies/action", [], ["a.mp4", "b.mkv"]),
    ]
    with (
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.path.exists",
            return_value=True,
        ),
        patch(
            "src.catalog.application.services.catalog_file_scanner.os.walk",
            return_value=iter(walk_return),
        ),
    ):
        files = use_case._find_all_video_files("/test/movies")

    assert files == ["/test/movies/action/a.mp4"]
