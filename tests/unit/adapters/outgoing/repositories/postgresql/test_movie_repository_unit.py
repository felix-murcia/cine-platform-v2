"""Tests unitarios del adaptador PostgresMovieRepository.

Todos los tests usan mocks. No se toca base de datos real.
"""
import unittest
from datetime import datetime
from uuid import UUID, uuid4
from unittest.mock import ANY, Mock, patch

from adapters.outgoing.repositories.postgresql.movie_repository import (
    PostgresMovieRepository,
    _domain_to_model,
    _model_to_domain,
    _poster_data_url,
    _data_url_to_bytes,
)
from src.catalog.domain.models import Movie
from src.catalog.domain.filters import MovieFilter

MODULE = "adapters.outgoing.repositories.postgresql.movie_repository"


def _build_movie(movie_id=None, **overrides):
    data = dict(
        id=movie_id if movie_id is not None else uuid4(),
        title="Inception",
        year=2010,
        path="/movies/inception.mkv",
        filename="inception.mkv",
        thumbnail="/thumbs/inception.jpg",
        duration=148,
        size=2_000_000_000,
        imdb_id="tt1375666",
        plot="Un ladrón de sueños.",
        genre="Sci-Fi",
        director="Christopher Nolan",
        actors="Leonardo DiCaprio",
        poster="https://image.tmdb.org/poster/inception.jpg",
        imdb_rating=8.8,
        runtime=148,
        language="en",
        country="USA",
        awards="Oscar",
        box_office="$836M",
        production="Legendary",
        codec="h264",
        resolution="1080p",
        is_optimized=True,
        optimized_profile="av1",
        metadata_source="omdb",
        trailer_url="https://youtube.com/trailer",
        created_at=datetime(2026, 1, 1),
    )
    data.update(overrides)
    return Movie(**data)


class PostgresMovieRepositoryUnitTests(unittest.TestCase):
    """Tests unitarios de PostgresMovieRepository con sesión mockeada."""

    def setUp(self):
        self.session = Mock()
        self.mock_query = Mock()
        self.session.query.return_value = self.mock_query
        self.mock_query.filter.return_value = self.mock_query
        self.mock_query.offset.return_value = self.mock_query
        self.mock_query.limit.return_value = self.mock_query
        self.mock_query.order_by.return_value = self.mock_query
        self.mock_query.count.return_value = 0
        self.mock_query.all.return_value = []
        self.mock_query.first.return_value = None
        self.session.get.return_value = None
        # Default auto_commit=True for legacy behavior tests
        self.repo = PostgresMovieRepository(self.session, auto_commit=True)

    # ------------------------------------------------------------------
    # save
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.id_value")
    @patch(f"{MODULE}.MovieModel")
    def test_save_adds_flushes_commits_and_returns_domain(self, mock_movie_model, mock_id_value):
        movie = _build_movie()
        mock_id_value.return_value = uuid4()
        model_mock = Mock()
        mock_movie_model.return_value = model_mock

        result = self.repo.save(movie)

        self.session.add.assert_called_once_with(model_mock)
        # With auto_commit=True, commit is called (not flush)
        self.session.commit.assert_called()
        self.session.flush.assert_not_called()
        mock_id_value.assert_called_once_with(movie.id)
        self.assertIsInstance(result, Movie)
        self.assertEqual(result.title, movie.title)

    # ------------------------------------------------------------------
    # update
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.id_value")
    @patch(f"{MODULE}.MovieModel")
    def test_update_with_none_id_raises_value_error(self, mock_movie_model, mock_id_value):
        movie = Movie(id=None, title="Sin id")

        with self.assertRaises(ValueError) as ctx:
            self.repo.update(movie)

        self.assertIn("movie.id es requerido", str(ctx.exception))
        self.session.get.assert_not_called()
        self.session.flush.assert_not_called()
        self.session.commit.assert_not_called()

    @patch(f"{MODULE}.id_value")
    @patch(f"{MODULE}.MovieModel")
    def test_update_with_missing_model_raises_value_error(self, mock_movie_model, mock_id_value):
        movie = _build_movie()
        mock_id_value.return_value = movie.id
        self.session.get.return_value = None

        with self.assertRaises(ValueError) as ctx:
            self.repo.update(movie)

        self.assertIn("no existe", str(ctx.exception))
        self.session.get.assert_called_once_with(ANY, str(movie.id))
        self.session.flush.assert_not_called()
        self.session.commit.assert_not_called()

    @patch(f"{MODULE}.id_value")
    @patch(f"{MODULE}.MovieModel")
    def test_update_with_found_model_sets_fields_and_returns_domain(self, mock_movie_model, mock_id_value):
        movie = _build_movie()
        mock_id_value.return_value = movie.id
        model_mock = Mock()
        self.session.get.return_value = model_mock

        result = self.repo.update(movie)

        self.session.get.assert_called_once_with(ANY, str(movie.id))
        self.assertEqual(model_mock.title, movie.title)
        self.assertEqual(model_mock.year, movie.year)
        self.assertEqual(model_mock.genre, movie.genre)
        self.assertEqual(model_mock.imdb_id, movie.imdb_id)
        self.assertEqual(model_mock.poster, movie.poster)
        # With auto_commit=True, commit is called (not flush)
        self.session.commit.assert_called()
        self.session.flush.assert_not_called()
        self.assertIsInstance(result, Movie)

    # ------------------------------------------------------------------
    # delete
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_delete_existing_returns_true(self, mock_movie_model):
        model_mock = Mock()
        self.session.get.return_value = model_mock

        result = self.repo.delete(str(uuid4()))

        self.assertTrue(result)
        self.session.delete.assert_called_once_with(model_mock)
        # With auto_commit=True, commit is called (not flush)
        self.session.commit.assert_called()
        self.session.flush.assert_not_called()

    @patch(f"{MODULE}.MovieModel")
    def test_delete_missing_returns_false(self, mock_movie_model):
        self.session.get.return_value = None

        result = self.repo.delete(str(uuid4()))

        self.assertFalse(result)
        self.session.delete.assert_not_called()
        self.session.flush.assert_not_called()
        self.session.commit.assert_not_called()

    # ------------------------------------------------------------------
    # get_by_id
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_get_by_id_existing_returns_domain(self, mock_movie_model):
        movie_id = str(uuid4())
        model_mock = Mock()
        self.session.get.return_value = model_mock

        result = self.repo.get_by_id(movie_id)

        self.session.get.assert_called_once_with(ANY, movie_id)
        self.assertIsInstance(result, Movie)

    @patch(f"{MODULE}.MovieModel")
    def test_get_by_id_missing_returns_none(self, mock_movie_model):
        self.session.get.return_value = None

        result = self.repo.get_by_id(str(uuid4()))

        self.assertIsNone(result)

    # ------------------------------------------------------------------
    # get_by_imdb_id
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_get_by_imdb_id_existing_returns_domain(self, mock_movie_model):
        model_mock = Mock()
        self.mock_query.filter.return_value.first.return_value = model_mock

        result = self.repo.get_by_imdb_id("tt1375666")

        self.session.query.assert_called_once_with(ANY)
        self.mock_query.filter.assert_called()
        self.mock_query.filter.return_value.first.assert_called()
        self.assertIsInstance(result, Movie)

    @patch(f"{MODULE}.MovieModel")
    def test_get_by_imdb_id_missing_returns_none(self, mock_movie_model):
        self.mock_query.filter.return_value.first.return_value = None

        result = self.repo.get_by_imdb_id("tt0000000")

        self.assertIsNone(result)

    # ------------------------------------------------------------------
    # list_paginated
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_list_paginated_returns_list_and_total(self, mock_movie_model):
        model_a = Mock()
        model_b = Mock()
        self.mock_query.count.return_value = 42
        self.mock_query.offset.return_value.limit.return_value.all.return_value = [model_a, model_b]

        result = self.repo.list_paginated(limit=10, offset=20)

        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result[0]), 2)
        self.assertEqual(result[1], 42)
        self.assertTrue(all(isinstance(m, Movie) for m in result[0]))
        self.mock_query.count.assert_called()
        self.mock_query.offset.assert_called_once_with(20)
        self.mock_query.limit.assert_called_once_with(10)

    # ------------------------------------------------------------------
    # list_paginated - orden estable (pagination determinista)
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_list_paginated_uses_id_tiebreaker_when_sort_desc(self, mock_movie_model):
        """Ante empates en la columna de orden, el id debe desempatar.

        Sin un desempate unico, dos paginas con LIMIT/OFFSET pueden devolver
        las mismas filas: PostgreSQL no garantiza el orden de los empates.
        """
        self.mock_query.offset.return_value.limit.return_value.all.return_value = []

        self.repo.list_paginated(limit=10, offset=20, sort="year", dir="desc")

        order_by = self.mock_query.order_by.call_args
        self.assertEqual(len(order_by.args), 2)
        self.assertIs(order_by.args[0], mock_movie_model.year.desc())
        self.assertIs(order_by.args[1], mock_movie_model.id.desc())

    @patch(f"{MODULE}.MovieModel")
    def test_list_paginated_uses_id_tiebreaker_when_sort_asc(self, mock_movie_model):
        """El desempate por id sigue la misma direccion que el sort pedido."""
        self.mock_query.offset.return_value.limit.return_value.all.return_value = []

        self.repo.list_paginated(limit=10, offset=0, sort="title", dir="asc")

        order_by = self.mock_query.order_by.call_args
        self.assertEqual(len(order_by.args), 2)
        self.assertIs(order_by.args[0], mock_movie_model.title.asc())
        self.assertIs(order_by.args[1], mock_movie_model.id.asc())

    @patch(f"{MODULE}.MovieModel")
    def test_list_paginated_default_sort_is_created_at_desc_with_id_tiebreaker(
        self, mock_movie_model
    ):
        """Sort por defecto: created_at desc, con id como desempate estable."""
        self.mock_query.offset.return_value.limit.return_value.all.return_value = []

        self.repo.list_paginated(limit=10, offset=0)

        order_by = self.mock_query.order_by.call_args
        self.assertEqual(len(order_by.args), 2)
        self.assertIs(order_by.args[0], mock_movie_model.created_at.desc())
        self.assertIs(order_by.args[1], mock_movie_model.id.desc())

    # ------------------------------------------------------------------
    # read list methods return lists
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_get_by_genre_returns_list(self, mock_movie_model):
        self.mock_query.filter.return_value.all.return_value = [Mock(), Mock()]
        result = self.repo.get_by_genre("Sci-Fi")
        self.assertEqual(len(result), 2)
        self.assertTrue(all(isinstance(m, Movie) for m in result))

    @patch(f"{MODULE}.MovieModel")
    def test_get_by_year_returns_list(self, mock_movie_model):
        self.mock_query.filter.return_value.all.return_value = [Mock()]
        result = self.repo.get_by_year(2010)
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], Movie)

    @patch(f"{MODULE}.MovieModel")
    def test_get_optimized_returns_list(self, mock_movie_model):
        self.mock_query.filter.return_value.all.return_value = [Mock(), Mock(), Mock()]
        result = self.repo.get_optimized()
        self.assertEqual(len(result), 3)

    @patch(f"{MODULE}.MovieModel")
    def test_search_returns_list(self, mock_movie_model):
        self.mock_query.filter.return_value.all.return_value = [Mock()]
        result = self.repo.search("inception")
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], Movie)

    @patch(f"{MODULE}.MovieModel")
    def test_get_random_returns_list(self, mock_movie_model):
        self.mock_query.limit.return_value.all.return_value = [Mock(), Mock()]
        result = self.repo.get_random(5)
        self.assertEqual(len(result), 2)

    @patch(f"{MODULE}.MovieModel")
    def test_get_recent_returns_list(self, mock_movie_model):
        self.mock_query.order_by.return_value.limit.return_value.all.return_value = [Mock()]
        result = self.repo.get_recent(10)
        self.assertEqual(len(result), 1)

    @patch(f"{MODULE}.MovieModel")
    def test_filter_movies_returns_list(self, mock_movie_model):
        self.mock_query.filter.return_value.all.return_value = [Mock(), Mock()]
        result = self.repo.filter_movies(["Sci-Fi", "Action"])
        self.assertEqual(len(result), 2)

    @patch(f"{MODULE}.MovieModel")
    def test_search_paginated_returns_list_and_total(self, mock_movie_model):
        self.mock_query.count.return_value = 7
        self.mock_query.offset.return_value.limit.return_value.all.return_value = [Mock()]
        result = self.repo.search_paginated("matrix", 5, 0)
        self.assertEqual(len(result[0]), 1)
        self.assertEqual(result[1], 7)

    # ------------------------------------------------------------------
    # list_filtered
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_list_filtered_applies_genre_year_optimized(self, mock_movie_model):
        filters = MovieFilter(genre="Sci-Fi", year=2010, optimized_only=True)
        self.mock_query.offset.return_value.limit.return_value.all.return_value = [Mock()]
        self.mock_query.count.return_value = 1

        result = self.repo.list_filtered(filters, limit=10, offset=0)

        self.assertEqual(len(result[0]), 1)
        self.assertEqual(result[1], 1)
        self.assertEqual(self.mock_query.filter.call_count, 3)
        self.mock_query.offset.assert_called_once_with(0)
        self.mock_query.limit.assert_called_once_with(10)

    @patch(f"{MODULE}.MovieModel")
    def test_list_filtered_without_criteria_applies_no_filters(self, mock_movie_model):
        filters = MovieFilter()
        self.mock_query.offset.return_value.limit.return_value.all.return_value = [Mock()]
        self.mock_query.count.return_value = 3

        result = self.repo.list_filtered(filters, 10, 0)

        self.assertEqual(result[1], 3)
        self.mock_query.filter.assert_not_called()

    # ------------------------------------------------------------------
    # list_all
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.MovieModel")
    def test_list_all_returns_list(self, mock_movie_model):
        self.mock_query.all.return_value = [Mock(), Mock(), Mock()]
        result = self.repo.list_all()
        self.assertEqual(len(result), 3)
        self.assertTrue(all(isinstance(m, Movie) for m in result))

    # ------------------------------------------------------------------
    # _poster_data_url
    # ------------------------------------------------------------------
    def test_poster_data_url_with_poster_image_returns_data_url(self):
        model = Mock()
        model.poster_image = b"stub"
        model.poster_mime = "image/png"
        model.poster = "https://example.com/poster.jpg"

        result = _poster_data_url(model)

        self.assertEqual(result, "data:image/png;base64,c3R1Yg==")

    def test_poster_data_url_without_poster_image_returns_poster_url(self):
        model = Mock()
        model.poster_image = None
        model.poster = "https://example.com/poster.jpg"

        result = _poster_data_url(model)

        self.assertEqual(result, "https://example.com/poster.jpg")

    def test_poster_data_url_without_mime_defaults_to_avif(self):
        model = Mock()
        model.poster_image = b"\x00"
        model.poster_mime = None
        model.poster = "https://example.com/poster.jpg"

        result = _poster_data_url(model)

        self.assertEqual(result, "data:image/avif;base64,AA==")

    # ------------------------------------------------------------------
    # _data_url_to_bytes
    # ------------------------------------------------------------------
    def test_data_url_to_bytes_valid_returns_bytes_and_mime(self):
        image, mime = _data_url_to_bytes("data:image/avif;base64,AAAA==")

        self.assertEqual(image, b"\x00\x00\x00")
        self.assertEqual(mime, "image/avif")

    def test_data_url_to_bytes_none_returns_none_none(self):
        self.assertEqual(_data_url_to_bytes(None), (None, None))

    def test_data_url_to_bytes_non_data_url_returns_none_none(self):
        self.assertEqual(_data_url_to_bytes("https://example.com/poster.jpg"), (None, None))
        self.assertEqual(_data_url_to_bytes(""), (None, None))

    # ------------------------------------------------------------------
    # _domain_to_model y _model_to_domain
    # ------------------------------------------------------------------
    @patch(f"{MODULE}.id_value")
    @patch(f"{MODULE}.MovieModel")
    def test_domain_to_model_copies_all_fields(self, mock_movie_model, mock_id_value):
        movie = _build_movie()
        expected_id = uuid4()
        mock_id_value.return_value = expected_id
        model_mock = Mock()
        mock_movie_model.return_value = model_mock

        result = _domain_to_model(movie)

        mock_id_value.assert_called_once_with(movie.id)
        self.assertEqual(result.id, expected_id)
        self.assertEqual(result.title, movie.title)
        self.assertEqual(result.year, movie.year)
        self.assertEqual(result.path, movie.path)
        self.assertEqual(result.filename, movie.filename)
        self.assertEqual(result.imdb_id, movie.imdb_id)
        self.assertEqual(result.genre, movie.genre)
        self.assertEqual(result.poster, movie.poster)
        # poster no es data URL -> poster_image y poster_mime None
        self.assertIsNone(result.poster_image)
        self.assertIsNone(result.poster_mime)

    def test_model_to_domain_copies_all_fields(self):
        model = Mock()
        model.id = uuid4()
        model.title = "Interstellar"
        model.year = 2014
        model.path = "/m/interstellar.mkv"
        model.filename = "interstellar.mkv"
        model.thumbnail = "/t/interstellar.jpg"
        model.duration = 169
        model.size = 3_000_000_000
        model.imdb_id = "tt0816692"
        model.plot = "Viaje interestelar."
        model.genre = "Sci-Fi"
        model.director = "Christopher Nolan"
        model.actors = "Matthew McConaughey"
        model.poster = "https://example.com/poster.jpg"
        model.poster_image = None
        model.poster_mime = None
        model.imdb_rating = 8.6
        model.runtime = 169
        model.language = "en"
        model.country = "USA"
        model.awards = "Oscar"
        model.box_office = "$677M"
        model.production = "Paramount"
        model.codec = "h265"
        model.resolution = "4K"
        model.is_optimized = False
        model.optimized_profile = None
        model.metadata_source = "local"
        model.trailer_url = "https://youtube.com/t"
        model.created_at = datetime(2026, 2, 2)

        result = _model_to_domain(model)

        self.assertIsInstance(result, Movie)
        self.assertEqual(result.id, str(model.id))
        self.assertEqual(result.title, "Interstellar")
        self.assertEqual(result.year, 2014)
        self.assertEqual(result.genre, "Sci-Fi")
        self.assertEqual(result.poster, "https://example.com/poster.jpg")
        self.assertEqual(result.imdb_rating, 8.6)
        self.assertEqual(result.created_at, datetime(2026, 2, 2))

    def test_model_to_domain_uses_poster_image_when_present(self):
        model = Mock()
        model.id = uuid4()
        model.title = "X"
        model.year = 2000
        model.path = "/x.mkv"
        model.filename = "x.mkv"
        model.thumbnail = None
        model.duration = None
        model.size = None
        model.imdb_id = None
        model.plot = None
        model.genre = None
        model.director = None
        model.actors = None
        model.poster = "https://example.com/poster.jpg"
        model.poster_image = b"stuff"
        model.poster_mime = "image/jpeg"
        model.imdb_rating = None
        model.runtime = None
        model.language = None
        model.country = None
        model.awards = None
        model.box_office = None
        model.production = None
        model.codec = None
        model.resolution = None
        model.is_optimized = False
        model.optimized_profile = None
        model.metadata_source = "local"
        model.trailer_url = None
        model.created_at = None

        result = _model_to_domain(model)

        self.assertEqual(result.poster, "data:image/jpeg;base64,c3R1ZmY=")


if __name__ == "__main__":
    unittest.main()
