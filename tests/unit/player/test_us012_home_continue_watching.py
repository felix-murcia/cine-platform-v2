"""Tests TDD para US-012: Continuar viendo en inicio"""
from datetime import datetime

from src.catalog.domain.models import Movie
from src.player.application.use_cases.get_home_continue_watching import (
    GetHomeContinueWatchingUseCase,
)
from src.player.domain.models import MediaType, Progress


class FakeProgressRepository:
    def __init__(self, items):
        self._items = items

    def find_in_progress(self, user_id):
        return self._items


class FakeMovieReader:
    def __init__(self, movies):
        self._movies = movies

    def get_by_id(self, movie_id):
        return self._movies.get(str(movie_id))


class TestUS012HomeContinueWatching:
    """US-012 - Sección Continuar viendo en la página principal"""

    def build_use_case(self, progress_items, movies):
        return GetHomeContinueWatchingUseCase(
            FakeProgressRepository(progress_items), FakeMovieReader(movies)
        )

    def test_builds_cards_with_metadata_and_progress(self):
        """RED: Cada tarjeta muestra título, imagen y progreso"""
        progress = Progress(
            media_type=MediaType.MOVIE,
            media_id="m1",
            position=300,
            duration=1000,
            last_watched=datetime.now(),
        )
        movie = Movie(id=None, title="Dune", poster="dune.jpg")
        use_case = self.build_use_case([progress], {"m1": movie})

        cards = use_case.execute("user-1")

        assert len(cards) == 1
        assert cards[0].title == "Dune"
        assert cards[0].poster == "dune.jpg"
        assert cards[0].progress_percentage == 30.0

    def test_each_card_allows_resuming(self):
        """RED: Cada elemento permite continuar la reproducción"""
        progress = Progress(
            media_type=MediaType.MOVIE,
            media_id="m1",
            position=300,
            duration=1000,
            last_watched=datetime.now(),
        )
        movie = Movie(title="Dune")
        use_case = self.build_use_case([progress], {"m1": movie})

        card = use_case.execute("user-1")[0]

        assert card.position == 300
        assert card.stream_path == "/api/v1/player/stream/movie/m1"

    def test_skips_missing_movies(self):
        """RED: Contenido eliminado no debe romper la sección"""
        progress = Progress(
            media_id="ghost",
            position=10,
            duration=100,
            last_watched=datetime.now(),
        )
        use_case = self.build_use_case([progress], {})

        assert use_case.execute("user-1") == []

    def test_empty_section_without_progress(self):
        """RED: Sin progreso la sección carga vacía"""
        use_case = self.build_use_case([], {})

        assert use_case.execute("user-1") == []

    def test_rejects_empty_user(self):
        """RED: Sin usuario la sección no se construye"""
        use_case = self.build_use_case([], {})

        try:
            use_case.execute("")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass